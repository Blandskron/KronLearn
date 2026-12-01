"""Rutas REST v1 para Motor de Evaluación (Evaluación y Seguimiento)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.repositories.evaluation_repo import EvaluationRepository
from app.schemas.evaluation import (
    EvaluateRubricRequest,
    EvaluationAndAdaptationSignal,
    GenerateLevelRequest,
    GenerateLevelResponse,
)
from app.services.ai_evaluator import EvaluationAIService

router = APIRouter(prefix="/evaluation", tags=["evaluation-evaluation-engine"])


@router.post("/evaluate-rubric", response_model=EvaluationAndAdaptationSignal, status_code=status.HTTP_201_CREATED)
@router.post("/evaluate", response_model=EvaluationAndAdaptationSignal, status_code=status.HTTP_201_CREATED)
async def evaluate_submission(
    payload: EvaluateRubricRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await EvaluationAIService.evaluate_and_persist(db, user.user_ref, payload)


@router.post("/generate-level", response_model=GenerateLevelResponse)
async def generate_level(
    payload: GenerateLevelRequest,
    _user: AuthUser = Depends(get_current_user),
):
    return await EvaluationAIService.generate_questions(payload)


@router.get("/evaluations/me")
def list_my_evaluations(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    rows = EvaluationRepository.list_user_evaluations(db, user.user_ref)
    return [r.signal_payload for r in rows]
