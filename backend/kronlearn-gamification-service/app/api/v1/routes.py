from collections import OrderedDict
from datetime import date, timedelta
import logging
from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session
from kronlearn_shared.security import APIKeyValidator
from app.core.config import get_settings
from app.core.security import get_current_user, AuthUser
from app.models.base_model import SessionLocal, UserPoints
from app.schemas.base_schema import PointsAddIn, PointsAddOut, UserPointsOut
from app.repositories.base_repository import PointsRepository
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/gamification", tags=["gamification"])

_PROCESSED_IDEMPOTENCY_KEYS: OrderedDict[str, None] = OrderedDict()
_MAX_IDEMPOTENCY_KEYS = 10000
_USER_STREAKS: dict[str, dict] = {}


class StreakCheckinIn(BaseModel):
    minutes_studied: int = Field(default=15, ge=1, le=600)
    daily_goal_minutes: int = Field(default=20, ge=5, le=240)
    use_freeze: bool = False


class StreakStatusOut(BaseModel):
    user_ref: str
    current_streak: int
    longest_streak: int
    freeze_available: int
    daily_goal_minutes: int
    minutes_today: int
    active_dates: list[str]


# Schema para endpoints internos
class InternalPointsAddIn(BaseModel):
    user_ref: str = Field(..., min_length=1, max_length=128)
    points: int = Field(..., ge=-10000, le=10000)
    reason: str = Field(default="", max_length=255)
    idempotency_key: str | None = Field(default=None, max_length=128)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/points/me", response_model=UserPointsOut)
def get_my_points(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    row = PointsRepository.get_user_points(db, user_ref=user.user_ref)
    total = row.total_points if row else 0
    return UserPointsOut(user_ref=user.user_ref, total_points=total)


@router.post("/points/add", response_model=PointsAddOut)
def add_points(
    payload: PointsAddIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    if not user.has_any_role({"admin"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo administradores o servicios autorizados pueden otorgar puntos",
        )
    target_ref = payload.target_user_ref or user.user_ref
    row = PointsRepository.add_points(db, user_ref=target_ref, delta=payload.points)
    return PointsAddOut(user_ref=target_ref, delta_points=payload.points, total_points=row.total_points)


@router.get("/ranking")
def get_ranking(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    rows = db.query(UserPoints).order_by(UserPoints.total_points.desc()).limit(limit).all()
    return [
        {"rank": idx, "user_ref": r.user_ref, "total_points": r.total_points}
        for idx, r in enumerate(rows, start=1)
    ]


@router.get("/ranking/admin")
def get_ranking_admin(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    if not user.has_any_role({"admin"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo administradores pueden acceder al ranking administrativo",
        )
    rows = db.query(UserPoints).order_by(UserPoints.total_points.desc()).limit(limit).all()
    return [
        {"rank": idx, "user_ref": r.user_ref, "total_points": r.total_points}
        for idx, r in enumerate(rows, start=1)
    ]


@router.post("/points/add-internal", response_model=PointsAddOut)
def add_points_internal(
    payload: InternalPointsAddIn,
    db: Session = Depends(get_db),
    x_api_key: str = Header(None, alias="X-API-KEY"),
):
    """
    Endpoint interno para que otros servicios otorguen puntos.
    Requiere X-API-KEY configurada y validada en tiempo constante.
    """
    settings = get_settings()
    validator = APIKeyValidator(settings.INTERNAL_API_KEYS.split(","))
    validator.verify(x_api_key)

    if payload.idempotency_key:
        idem_key = f"{payload.user_ref}:{payload.idempotency_key}"
        if idem_key in _PROCESSED_IDEMPOTENCY_KEYS:
            existing = PointsRepository.get_user_points(db, user_ref=payload.user_ref)
            return PointsAddOut(
                user_ref=payload.user_ref,
                delta_points=0,
                total_points=existing.total_points if existing else 0,
            )
        _PROCESSED_IDEMPOTENCY_KEYS[idem_key] = None
        if len(_PROCESSED_IDEMPOTENCY_KEYS) > _MAX_IDEMPOTENCY_KEYS:
            _PROCESSED_IDEMPOTENCY_KEYS.popitem(last=False)

    # Agregar puntos al usuario de forma atómica
    row = PointsRepository.add_points(db, user_ref=payload.user_ref, delta=payload.points)

    logger.info("Puntos internos actualizados para user_ref=%s delta=%d", payload.user_ref, payload.points)

    return PointsAddOut(
        user_ref=payload.user_ref,
        delta_points=payload.points,
        total_points=row.total_points
    )


def _get_or_init_streak(user_ref: str) -> dict:
    return _USER_STREAKS.setdefault(
        user_ref,
        {
            "current_streak": 0,
            "longest_streak": 0,
            "freeze_available": 1,
            "daily_goal_minutes": 20,
            "minutes_by_date": {},
            "last_active_date": None,
        },
    )


@router.get("/streak/me", response_model=StreakStatusOut)
def get_my_streak(user: AuthUser = Depends(get_current_user)):
    state = _get_or_init_streak(user.user_ref)
    today = date.today().isoformat()
    return StreakStatusOut(
        user_ref=user.user_ref,
        current_streak=state["current_streak"],
        longest_streak=state["longest_streak"],
        freeze_available=state["freeze_available"],
        daily_goal_minutes=state["daily_goal_minutes"],
        minutes_today=state["minutes_by_date"].get(today, 0),
        active_dates=sorted(state["minutes_by_date"].keys())[-30:],
    )


@router.post("/streak/checkin", response_model=StreakStatusOut)
def checkin_streak(payload: StreakCheckinIn, user: AuthUser = Depends(get_current_user)):
    state = _get_or_init_streak(user.user_ref)
    state["daily_goal_minutes"] = payload.daily_goal_minutes
    today_dt = date.today()
    today = today_dt.isoformat()
    yesterday = (today_dt - timedelta(days=1)).isoformat()
    two_days_ago = (today_dt - timedelta(days=2)).isoformat()

    state["minutes_by_date"][today] = state["minutes_by_date"].get(today, 0) + payload.minutes_studied
    last_date = state["last_active_date"]
    if last_date != today:
        if last_date == yesterday:
            state["current_streak"] += 1
        elif last_date == two_days_ago and payload.use_freeze and state["freeze_available"] > 0:
            state["freeze_available"] -= 1
            state["current_streak"] += 1
        else:
            state["current_streak"] = 1
        state["last_active_date"] = today
        state["longest_streak"] = max(state["longest_streak"], state["current_streak"])

    return StreakStatusOut(
        user_ref=user.user_ref,
        current_streak=state["current_streak"],
        longest_streak=state["longest_streak"],
        freeze_available=state["freeze_available"],
        daily_goal_minutes=state["daily_goal_minutes"],
        minutes_today=state["minutes_by_date"][today],
        active_dates=sorted(state["minutes_by_date"].keys())[-30:],
    )
