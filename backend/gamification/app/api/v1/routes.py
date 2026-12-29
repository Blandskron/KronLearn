import logging
import time

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, status
from kronlearn_shared.contracts import (
    BadgesContract,
    GamificationErasureResultContract,
    GamificationExportContract,
    GamificationPreferencesContract,
    HiddenLeaderboardHandlesContract,
    PointsAwardContract,
    PointsAwardResultContract,
    PointsBalanceContract,
    PointsHistoryContract,
    StudyEventContract,
    StudyEventResultContract,
)
from kronlearn_shared.security import SlidingWindowRateLimiter, create_internal_service_dependency
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import RANKING_SECONDS
from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.schemas.gamification import (
    AdminPointsAdjustmentIn,
    RankingAdminEntryOut,
    RankingEntryOut,
    StreakCheckinIn,
    StreakSettingsIn,
    StreakStatusOut,
)
from app.services.notifier import Notifier, PendingNotification
from app.services.points_service import DailyCapExceeded, PointsService
from app.services.privacy_service import PrivacyService
from app.services.streak_service import StreakService, parse_timezone

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/gamification", tags=["gamification"])

ADMIN_ISSUER = "admin"


# Límite por usuario (por réplica) en endpoints de estudiante: lecturas y escrituras por separado.
user_read_limiter = SlidingWindowRateLimiter()
user_write_limiter = SlidingWindowRateLimiter()


def reading_user(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    user_read_limiter.check(user.user_ref, limit=get_settings().RATE_LIMIT_READS_PER_MINUTE, window_seconds=60)
    return user


def writing_user(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    user_write_limiter.check(user.user_ref, limit=get_settings().RATE_LIMIT_WRITES_PER_MINUTE, window_seconds=60)
    return user


def _seconds_until_next_utc_day() -> int:
    now = datetime.now(timezone.utc)
    tomorrow = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
    return max(1, int((tomorrow - now).total_seconds()))


def _require_admin(user: AuthUser, detail: str) -> None:
    if not user.has_any_role({"admin"}):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def _kroniam_config() -> dict[str, str | None]:
    cfg = get_settings()
    return {
        "server_url": cfg.KRONIAM_SERVER_URL,
        "client_id": cfg.KRONIAM_API_CLIENT_ID,
        "client_secret": cfg.KRONIAM_API_CLIENT_SECRET,
        "resource": cfg.KRONIAM_RESOURCE,
        "issuer": cfg.KRONIAM_ISSUER or None,
        "allowed_organizations": cfg.KRONIAM_ALLOWED_ORGANIZATIONS,
        "admin_subs": cfg.KRONIAM_ADMIN_SUBS,
    }


require_internal_issuer = create_internal_service_dependency(
    valid_keys_provider=lambda: get_settings().internal_api_keys,
    kroniam_config_provider=_kroniam_config,
)


def _notify_after_commit(background_tasks: BackgroundTasks, notifications: list[PendingNotification]) -> None:
    if notifications:
        background_tasks.add_task(Notifier.send_all, notifications)


@router.get("/points/me", response_model=PointsBalanceContract)
def get_my_points(db: Session = Depends(get_db), user: AuthUser = Depends(reading_user)):
    """Saldo con rango actual y avance al siguiente (compatible con la respuesta 1.x)."""
    return PointsService.balance_contract(db, user.user_ref)


@router.get("/badges/me", response_model=BadgesContract)
def get_my_badges(db: Session = Depends(get_db), user: AuthUser = Depends(reading_user)):
    """Catálogo de insignias con las obtenidas por el usuario y la fecha en que las obtuvo."""
    return PointsService.badges(db, user.user_ref)


@router.get("/points/me/history", response_model=PointsHistoryContract)
def get_my_points_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10_000),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(reading_user),
):
    """Historial de movimientos del propio usuario, del más reciente al más antiguo."""
    return PointsService.history(db, user.user_ref, limit=limit, offset=offset)


@router.post("/points/add", response_model=PointsAwardResultContract)
def add_points(
    payload: AdminPointsAdjustmentIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Ajuste administrativo auditado: queda en el ledger con el administrador que lo hizo y su motivo."""
    _require_admin(user, "Solo administradores pueden ajustar puntos")
    limit = get_settings().ADMIN_ADJUSTMENT_LIMIT
    if abs(payload.points) > limit:
        raise HTTPException(
            status_code=422,
            detail=f"El ajuste supera el límite permitido de ±{limit} puntos",
        )
    outcome = PointsService.award(
        db,
        user_ref=payload.target_user_ref,
        points=payload.points,
        source="admin_adjustment",
        issuer_service=ADMIN_ISSUER,
        reason=payload.reason,
        actor_ref=user.user_ref,
        idempotency_key=payload.idempotency_key,
    )
    _notify_after_commit(background_tasks, outcome.notifications)
    return outcome.result


@router.post("/points/add-internal", response_model=PointsAwardResultContract)
def add_points_internal(
    payload: PointsAwardContract,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    issuer: str = Depends(require_internal_issuer),
):
    """Otorgamiento desde otros servicios (cuenta de servicio KronIAM o X-API-KEY).

    La idempotencia se acota por (servicio emisor, usuario, idempotency_key) y es persistente.
    """
    if not payload.idempotency_key:
        logger.warning(
            "Otorgamiento sin idempotency_key (emisor=%s, source=%s): un reintento podría duplicar puntos",
            issuer,
            payload.source,
        )
    try:
        outcome = PointsService.award(
            db,
            user_ref=payload.user_ref,
            points=payload.points,
            source=payload.source,
            issuer_service=issuer,
            reason=payload.reason,
            source_ref=payload.source_ref,
            idempotency_key=payload.idempotency_key,
            daily_cap=get_settings().POINTS_DAILY_CAP_PER_ISSUER,
        )
    except DailyCapExceeded as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"El servicio {issuer} alcanzó su tope diario de XP para este usuario "
                f"({exc.issued_today}/{exc.cap}). El intento quedó registrado."
            ),
            headers={"Retry-After": str(_seconds_until_next_utc_day())},
        ) from exc
    _notify_after_commit(background_tasks, outcome.notifications)
    return outcome.result


@router.get("/ranking", response_model=list[RankingEntryOut])
def get_ranking(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10_000),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(reading_user),
):
    """Ranking público paginado, con identificadores seudonimizados. Los empates comparten posición."""
    started = time.perf_counter()
    try:
        return PointsService.ranking(db, limit=limit, offset=offset, viewer_ref=user.user_ref)
    finally:
        RANKING_SECONDS.observe(time.perf_counter() - started, endpoint="ranking")


@router.get("/ranking/me", response_model=RankingEntryOut)
def get_my_ranking(db: Session = Depends(get_db), user: AuthUser = Depends(reading_user)):
    """Posición propia, aunque esté fuera de la página visible del ranking."""
    started = time.perf_counter()
    try:
        return PointsService.my_ranking(db, user.user_ref)
    finally:
        RANKING_SECONDS.observe(time.perf_counter() - started, endpoint="ranking_me")


@router.get("/ranking/admin", response_model=list[RankingAdminEntryOut])
def get_ranking_admin(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10_000),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Ranking administrativo: incluye user_ref para soporte y moderación (sin caché)."""
    _require_admin(user, "Solo administradores pueden acceder al ranking administrativo")
    return PointsService.ranking_admin(db, limit=limit, offset=offset)


@router.get("/streak/me", response_model=StreakStatusOut)
def get_my_streak(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(reading_user),
    x_timezone: str | None = Header(default=None, alias="X-Timezone"),
):
    """Racha vigente. Si el usuario no fijó zona horaria, se adopta la del header X-Timezone (IANA válida)."""
    return StreakService.status(db, user.user_ref, client_timezone=x_timezone)


@router.put("/streak/settings", response_model=StreakStatusOut)
def update_my_streak_settings(
    payload: StreakSettingsIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(writing_user),
):
    """Fija la zona horaria con la que se cuentan los días de estudio."""
    if parse_timezone(payload.timezone) is None:
        raise HTTPException(
            status_code=422, detail="timezone debe ser una zona IANA válida (por ejemplo America/Santiago)"
        )
    return StreakService.update_timezone(db, user.user_ref, payload.timezone)


@router.post("/streak/checkin", response_model=StreakStatusOut, deprecated=True)
def checkin_streak(
    payload: StreakCheckinIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(writing_user),
    x_timezone: str | None = Header(default=None, alias="X-Timezone"),
):
    """Obsoleto: ya no suma días. La racha solo avanza con estudio registrado por los servicios.

    Se conserva para clientes 1.x: devuelve el estado y, si llega una zona horaria válida, la guarda.
    """
    requested_zone = payload.timezone or x_timezone
    if payload.minutes_studied is not None or payload.use_freeze is not None:
        logger.info("checkin obsoleto con minutos/protector ignorados (user_ref=%s)", user.user_ref)
    if parse_timezone(requested_zone):
        return StreakService.update_timezone(db, user.user_ref, requested_zone)
    return StreakService.status(db, user.user_ref)


@router.post("/streak/events", response_model=StudyEventResultContract)
def record_study_event(
    payload: StudyEventContract,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    issuer: str = Depends(require_internal_issuer),
):
    """Registro de estudio sin puntos desde otros servicios (cuenta de servicio KronIAM o X-API-KEY)."""
    outcome = StreakService.record_event(
        db,
        user_ref=payload.user_ref,
        source=payload.source,
        source_ref=payload.source_ref,
        occurred_at=payload.occurred_at,
    )
    logger.info(
        "Evento de estudio emisor=%s source=%s user_ref=%s dia=%s nuevo=%s",
        issuer,
        payload.source,
        payload.user_ref,
        outcome.result.study_date,
        outcome.result.new_day,
    )
    _notify_after_commit(background_tasks, outcome.notifications)
    return outcome.result


@router.get("/preferences/me", response_model=GamificationPreferencesContract)
def get_my_preferences(db: Session = Depends(get_db), user: AuthUser = Depends(reading_user)):
    """Preferencias de visibilidad del usuario (por defecto aparece en el leaderboard)."""
    return PrivacyService.preferences(db, user.user_ref)


@router.put("/preferences/me", response_model=GamificationPreferencesContract)
def update_my_preferences(
    payload: GamificationPreferencesContract,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(writing_user),
):
    """Ocultarse (o volver a aparecer) en el ranking global y la liga semanal. Efecto inmediato."""
    return PrivacyService.update_preferences(db, user.user_ref, payload)


# --- Endpoints internos (X-API-KEY). nginx los bloquea desde fuera y descarta X-API-KEY externa. ---


@router.get("/internal/users/{user_ref}/export", response_model=GamificationExportContract)
def export_user_data(
    user_ref: str,
    db: Session = Depends(get_db),
    issuer: str = Depends(require_internal_issuer),
):
    """Portabilidad DSAR: todos los datos de gamificación del usuario (orquestado por learner-profile)."""
    logger.info("Exportación DSAR de gamificación solicitada por %s", issuer)
    return PrivacyService.export(db, user_ref)


@router.delete("/internal/users/{user_ref}", response_model=GamificationErasureResultContract)
def erase_user_data(
    user_ref: str,
    db: Session = Depends(get_db),
    issuer: str = Depends(require_internal_issuer),
):
    """Supresión DSAR: borra saldo, historial, insignias, racha, días y rechazos del usuario. Idempotente."""
    logger.info("Supresión DSAR de gamificación solicitada por %s", issuer)
    return PrivacyService.erase(db, user_ref)


@router.get("/internal/leaderboard/hidden-handles", response_model=HiddenLeaderboardHandlesContract)
def get_hidden_handles(
    db: Session = Depends(get_db),
    _issuer: str = Depends(require_internal_issuer),
):
    """Handles seudonimizados de quienes no quieren aparecer (challenges los excluye de la liga semanal)."""
    return PrivacyService.hidden_handles(db)
