"""Reglas de negocio de puntos: cada movimiento es una transacción atómica sobre ledger, saldo,
insignias de rango y (si el origen es de estudio) racha."""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, time as day_time, timezone
from threading import Lock

from kronlearn_shared.contracts import (
    STUDY_SOURCES,
    BadgeContract,
    BadgesContract,
    PointsAwardResultContract,
    PointsBalanceContract,
    PointsHistoryContract,
    PointsTransactionContract,
)
from kronlearn_shared.security import pseudonymize_ref
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import RANKING_CACHE, record_award
from app.models.gamification import PointsAwardRejection, PointsTransaction
from app.repositories.points_repository import PointsRepository
from app.repositories.progress_repository import BadgeRepository
from app.schemas.gamification import RankingAdminEntryOut, RankingEntryOut
from app.services import notifier, tiers
from app.services.notifier import PendingNotification
from app.services.streak_service import StreakService

logger = logging.getLogger(__name__)


class _RankingCache:
    """Caché corta en proceso de páginas del ranking (sin datos del lector: is_me se calcula aparte).

    Cada réplica puede mostrar datos con hasta RANKING_CACHE_SECONDS de atraso; un movimiento de puntos
    en esta réplica la invalida para que quien acaba de ganar XP vea el cambio.
    """

    _lock = Lock()
    _pages: dict[tuple[int, int], tuple[float, list[tuple[int, str, int]]]] = {}

    @classmethod
    def get(cls, key: tuple[int, int]) -> list[tuple[int, str, int]] | None:
        with cls._lock:
            hit = cls._pages.get(key)
            if hit and hit[0] > time.monotonic():
                return hit[1]
            return None

    @classmethod
    def put(cls, key: tuple[int, int], rows: list[tuple[int, str, int]], ttl: int) -> None:
        if ttl <= 0:
            return
        with cls._lock:
            cls._pages[key] = (time.monotonic() + ttl, rows)

    @classmethod
    def clear(cls) -> None:
        with cls._lock:
            cls._pages.clear()


class DailyCapExceeded(Exception):
    """El emisor superó su tope diario de XP para este usuario; el intento quedó registrado."""

    def __init__(self, *, issued_today: int, cap: int, requested: int) -> None:
        self.issued_today, self.cap, self.requested = issued_today, cap, requested
        super().__init__(f"Tope diario alcanzado: {issued_today}/{cap} XP; se pidieron {requested}")


def _start_of_utc_day() -> datetime:
    now = datetime.now(timezone.utc)
    return datetime.combine(now.date(), day_time.min, tzinfo=timezone.utc)


@dataclass
class AwardOutcome:
    """Resultado del otorgamiento y notificaciones a enviar después del commit."""

    result: PointsAwardResultContract
    notifications: list[PendingNotification] = field(default_factory=list)


class PointsService:
    @staticmethod
    def balance(db: Session, user_ref: str) -> int:
        row = PointsRepository.get_user_points(db, user_ref)
        return row.total_points if row else 0

    @classmethod
    def award(
        cls,
        db: Session,
        *,
        user_ref: str,
        points: int,
        source: str,
        issuer_service: str,
        reason: str = "",
        source_ref: str | None = None,
        actor_ref: str | None = None,
        idempotency_key: str | None = None,
        daily_cap: int | None = None,
    ) -> AwardOutcome:
        """Aplica un movimiento de puntos una sola vez por (emisor, usuario, idempotency_key).

        En una sola transacción: bloquea el saldo, recorta el delta para que el saldo no baje de 0,
        actualiza el saldo, inserta el movimiento, otorga las insignias de rango alcanzadas y, si el
        origen es de estudio, cuenta el día en la racha. Si otra petición con la misma clave gana la
        carrera, la restricción única revierte esta transacción completa y se responde como duplicado.

        ``daily_cap``: máximo de XP positivos que este emisor puede otorgar al usuario por día UTC. Se
        comprueba con el saldo bloqueado, así que dos peticiones simultáneas no pueden esquivarlo. Si se
        supera, no se aplica nada, el intento se registra en ``points_award_rejections`` y se lanza
        ``DailyCapExceeded``.
        """
        if idempotency_key:
            existing = PointsRepository.find_transaction(
                db, issuer_service=issuer_service, user_ref=user_ref, idempotency_key=idempotency_key
            )
            if existing:
                record_award(issuer=issuer_service, source=source, outcome="duplicate")
                return AwardOutcome(result=cls._duplicate_result(db, existing))

        try:
            current = PointsRepository.lock_balance(db, user_ref)
            if daily_cap and points > 0:
                issued = PointsRepository.issued_since(
                    db, user_ref=user_ref, issuer_service=issuer_service, since=_start_of_utc_day()
                )
                if issued + points > daily_cap:
                    raise DailyCapExceeded(issued_today=issued, cap=daily_cap, requested=points)
            applied = max(points, -current)
            new_total = current + applied
            PointsRepository.set_balance(db, user_ref, new_total)
            transaction = PointsRepository.add_transaction(
                db,
                PointsTransaction(
                    user_ref=user_ref,
                    delta_requested=points,
                    delta_applied=applied,
                    balance_after=new_total,
                    source=source,
                    source_ref=source_ref,
                    reason=reason,
                    issuer_service=issuer_service,
                    actor_ref=actor_ref,
                    idempotency_key=idempotency_key,
                ),
            )
            transaction_id = transaction.id
            pending: list[PendingNotification] = []
            if applied > 0:
                pending.extend(cls._grant_tier_badges(db, user_ref, new_total, transaction_id))
            if source in STUDY_SOURCES:
                study = StreakService.register_study(db, user_ref=user_ref, source=source, source_ref=source_ref)
                pending.extend(study.notifications)
            db.commit()
        except IntegrityError:
            db.rollback()
            if idempotency_key:
                existing = PointsRepository.find_transaction(
                    db, issuer_service=issuer_service, user_ref=user_ref, idempotency_key=idempotency_key
                )
                if existing:
                    record_award(issuer=issuer_service, source=source, outcome="duplicate")
                    return AwardOutcome(result=cls._duplicate_result(db, existing))
            record_award(issuer=issuer_service, source=source, outcome="error")
            raise
        except DailyCapExceeded as exc:
            db.rollback()
            record_award(issuer=issuer_service, source=source, outcome="daily_cap")
            cls._record_rejection(
                db,
                user_ref=user_ref,
                issuer_service=issuer_service,
                source=source,
                points=points,
                idempotency_key=idempotency_key,
                reason="daily_cap",
            )
            logger.warning(
                "Otorgamiento rechazado por tope diario user_ref=%s emisor=%s source=%s pedido=%d emitido_hoy=%d tope=%d",
                user_ref,
                issuer_service,
                source,
                points,
                exc.issued_today,
                exc.cap,
            )
            raise
        except Exception:
            db.rollback()
            record_award(issuer=issuer_service, source=source, outcome="error")
            raise

        _RankingCache.clear()
        record_award(issuer=issuer_service, source=source, outcome="applied", applied=applied)
        logger.info(
            "Movimiento de puntos user_ref=%s emisor=%s source=%s pedido=%d aplicado=%d saldo=%d",
            user_ref,
            issuer_service,
            source,
            points,
            applied,
            new_total,
        )
        return AwardOutcome(
            result=PointsAwardResultContract(
                user_ref=user_ref,
                requested_delta=points,
                applied_delta=applied,
                total_points=new_total,
                duplicate=False,
                transaction_id=transaction_id,
                delta_points=applied,
            ),
            notifications=pending,
        )

    @staticmethod
    def _record_rejection(db: Session, **fields) -> None:
        try:
            db.add(PointsAwardRejection(**fields))
            db.commit()
        except Exception:
            db.rollback()
            logger.exception("No se pudo registrar el rechazo de otorgamiento (%s)", fields.get("reason"))

    @staticmethod
    def _grant_tier_badges(
        db: Session, user_ref: str, total_points: int, transaction_id: str
    ) -> list[PendingNotification]:
        """Otorga toda insignia de rango alcanzada que el usuario no tenga (idempotente y autorreparable).

        Solo notifica la de mayor rango nueva: si un movimiento salta varios rangos, llega un único aviso.
        """
        newly = [
            tier
            for tier in tiers.badge_tiers_up_to(total_points)
            if BadgeRepository.grant(db, user_ref, tier.badge_code, source_transaction_id=transaction_id)
        ]
        if not newly:
            return []
        top = newly[-1]
        logger.info("Insignias otorgadas user_ref=%s codigos=%s", user_ref, [t.badge_code for t in newly])
        return [notifier.badge_awarded(user_ref, badge_code=top.badge_code, tier_level=top.level, tier_name=top.name)]

    @classmethod
    def _duplicate_result(cls, db: Session, existing: PointsTransaction) -> PointsAwardResultContract:
        return PointsAwardResultContract(
            user_ref=existing.user_ref,
            requested_delta=existing.delta_requested,
            applied_delta=0,
            total_points=cls.balance(db, existing.user_ref),
            duplicate=True,
            transaction_id=existing.id,
            delta_points=0,
        )

    @classmethod
    def balance_contract(cls, db: Session, user_ref: str) -> PointsBalanceContract:
        total = cls.balance(db, user_ref)
        current = tiers.tier_for(total)
        following = tiers.next_tier(current)
        if following is None:
            to_next, progress = None, 1.0
        else:
            span = following.min_points - current.min_points
            to_next = following.min_points - total
            progress = round((total - current.min_points) / span, 4)
        return PointsBalanceContract(
            user_ref=user_ref,
            total_points=total,
            tier=current.to_contract(),
            next_tier=following.to_contract() if following else None,
            points_to_next_tier=to_next,
            tier_progress=progress,
        )

    @classmethod
    def badges(cls, db: Session, user_ref: str) -> BadgesContract:
        """Catálogo completo con el estado del usuario. El rango inicial figura siempre desbloqueado."""
        owned = {b.badge_code: b.awarded_at for b in BadgeRepository.list_for_user(db, user_ref)}
        items = [
            BadgeContract(
                code=t.badge_code,
                title=t.name,
                level=t.level,
                required_points=t.min_points,
                unlocked=t.level == 1 or t.badge_code in owned,
                awarded_at=owned.get(t.badge_code),
            )
            for t in tiers.catalog()
        ]
        return BadgesContract(user_ref=user_ref, total_points=cls.balance(db, user_ref), items=items)

    @staticmethod
    def history(db: Session, user_ref: str, *, limit: int, offset: int) -> PointsHistoryContract:
        rows = PointsRepository.list_transactions(db, user_ref, limit=limit + 1, offset=offset)
        has_more = len(rows) > limit
        return PointsHistoryContract(
            items=[
                PointsTransactionContract(
                    id=r.id,
                    delta=r.delta_applied,
                    balance_after=r.balance_after,
                    source=r.source,
                    source_ref=r.source_ref,
                    reason=r.reason,
                    created_at=r.created_at,
                )
                for r in rows[:limit]
            ],
            next_offset=offset + limit if has_more else None,
        )

    @staticmethod
    def _ranking_rows(db: Session, *, limit: int, offset: int) -> list[tuple[int, str, int]]:
        key = (limit, offset)
        rows = _RankingCache.get(key)
        RANKING_CACHE.inc(result="miss" if rows is None else "hit")
        if rows is None:
            rows = PointsRepository.ranking_page(db, limit=limit, offset=offset)
            _RankingCache.put(key, rows, get_settings().RANKING_CACHE_SECONDS)
        return rows

    @classmethod
    def ranking(cls, db: Session, *, limit: int, offset: int = 0, viewer_ref: str) -> list[RankingEntryOut]:
        salt = get_settings().PII_PSEUDONYM_SALT or None
        return [
            RankingEntryOut(
                rank=position,
                handle=pseudonymize_ref(user_ref, salt=salt),
                total_points=total,
                is_me=user_ref == viewer_ref,
            )
            for position, user_ref, total in cls._ranking_rows(db, limit=limit, offset=offset)
        ]

    @classmethod
    def my_ranking(cls, db: Session, user_ref: str) -> RankingEntryOut:
        """Posición propia aunque esté fuera de la página visible (sin caché: es una sola cuenta).

        Si el usuario se ocultó, ``rank`` es la posición que tendría entre los visibles y ``hidden`` es True.
        """
        row = PointsRepository.get_user_points(db, user_ref)
        total = row.total_points if row else 0
        return RankingEntryOut(
            rank=PointsRepository.position_of(db, total),
            handle=pseudonymize_ref(user_ref, salt=get_settings().PII_PSEUDONYM_SALT or None),
            total_points=total,
            is_me=True,
            hidden=bool(row and row.hidden_from_leaderboard),
        )

    @classmethod
    def ranking_admin(cls, db: Session, *, limit: int, offset: int = 0) -> list[RankingAdminEntryOut]:
        salt = get_settings().PII_PSEUDONYM_SALT or None
        return [
            RankingAdminEntryOut(
                rank=position,
                user_ref=user_ref,
                handle=pseudonymize_ref(user_ref, salt=salt),
                total_points=total,
            )
            for position, user_ref, total in PointsRepository.ranking_page(db, limit=limit, offset=offset)
        ]
