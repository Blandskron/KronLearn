from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session
from kronlearn_shared.security import APIKeyValidator
from app.core.config import get_settings
from app.core.security import get_current_user, AuthUser
from app.models.base_model import SessionLocal, UserPoints
from app.schemas.base_schema import PointsAddIn, PointsAddOut, UserPointsOut
from app.repositories.base_repository import PointsRepository
from pydantic import BaseModel

router = APIRouter(prefix="/gamification", tags=["gamification"])

# Schema para endpoints internos
class InternalPointsAddIn(BaseModel):
    user_ref: str
    points: int
    reason: str = ""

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
    if "admin" not in user.scopes:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo administradores o servicios autorizados pueden otorgar puntos",
        )
    row = PointsRepository.add_points(db, user_ref=user.user_ref, delta=payload.points)
    return PointsAddOut(user_ref=user.user_ref, delta_points=payload.points, total_points=row.total_points)


@router.get("/ranking")
@router.get("/ranking/admin")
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

    # Agregar puntos al usuario
    row = PointsRepository.add_points(db, user_ref=payload.user_ref, delta=payload.points)

    print(f"[GAMIFICATION] +{payload.points} puntos → {payload.user_ref}: {payload.reason}")

    return PointsAddOut(
        user_ref=payload.user_ref,
        delta_points=payload.points,
        total_points=row.total_points
    )
