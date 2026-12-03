"""Rutas REST v1 para QuickTraining (siempre vía repositorio, activas y paginadas)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.repositories.curriculum_repo import QuickTrainingRepository
from app.schemas.curriculum import (
    QuickTrainingAnswerIn,
    QuickTrainingAnswerOut,
    QuickTrainingCreate,
    QuickTrainingOut,
)

router = APIRouter(prefix="/training", tags=["training"])


@router.get("/", response_model=list[QuickTrainingOut])
def list_training(
    topic: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    QuickTrainingRepository.ensure_default_seeded(db)
    return QuickTrainingRepository.list_active(db, topic=topic, limit=limit, offset=offset)


@router.get("/random", response_model=QuickTrainingOut)
def get_random_training(
    topic: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    QuickTrainingRepository.ensure_default_seeded(db)
    item = QuickTrainingRepository.get_random_active(db, topic=topic)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sin ejercicios disponibles")
    return item


@router.post("/", response_model=QuickTrainingOut, status_code=status.HTTP_201_CREATED)
def create_training(
    payload: QuickTrainingCreate,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    if not user.has_any_role({"admin", "instructor", "reviewer"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo administradores o revisores pueden crear ejercicios globales",
        )
    return QuickTrainingRepository.create(db, payload)


@router.post("/{training_id}/answer", response_model=QuickTrainingAnswerOut)
def answer_training(
    training_id: str,
    payload: QuickTrainingAnswerIn,
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    item = QuickTrainingRepository.get_by_id(db, training_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ejercicio no encontrado")
    return QuickTrainingAnswerOut(
        training_id=item.id,
        correct=payload.selected_option.upper() == item.correct_option.strip().upper(),
        correct_option=item.correct_option,
    )
