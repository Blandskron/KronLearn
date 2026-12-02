"""Rutas REST para debates comunitarios agnósticos a la temática."""

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.repositories.evaluation_repo import EvaluationRepository
from app.schemas.evaluation import DebateAnswerCreate, DebateAnswerOut, DebatePromptOut
from app.services.ai_evaluator import EvaluationAIService

router = APIRouter(prefix="/forum", tags=["forum"])


@router.get("/current", response_model=DebatePromptOut)
async def get_current_debate(
    topic: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    return await EvaluationAIService.get_or_create_debate(db, topic)


@router.post("/current/answer", response_model=DebateAnswerOut, status_code=status.HTTP_201_CREATED)
async def answer_current_debate(
    payload: DebateAnswerCreate | None = Body(default=None),
    content: str | None = Query(default=None),
    topic: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    final_content = (payload.content if payload else content or "").strip()
    if len(final_content) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El contenido de la respuesta debe tener al menos 2 caracteres",
        )
    final_topic = payload.topic if payload else topic
    debate = await EvaluationAIService.get_or_create_debate(db, final_topic)
    author = user.username or user.email or user.user_ref
    return EvaluationRepository.add_debate_answer(
        db=db,
        prompt_id=debate.id,
        user_ref=user.user_ref,
        author_name=author,
        content=final_content,
    )
