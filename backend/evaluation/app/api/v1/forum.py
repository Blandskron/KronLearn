"""Rutas REST para debates comunitarios agnósticos a la temática."""

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.repositories.evaluation_repo import EvaluationRepository
from app.schemas.evaluation import DebateAnswerCreate, DebateAnswerOut, DebatePromptOut
from app.services.ai_evaluator import EvaluationAIService

router = APIRouter(prefix="/forum", tags=["forum"])


class DebatePromptCreate(BaseModel):
    topic: str = Field(..., min_length=2, max_length=255)
    question_text: str = Field(..., min_length=5, max_length=2000)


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


@router.post("/prompts", response_model=DebatePromptOut, status_code=status.HTTP_201_CREATED)
def create_debate_prompt(
    payload: DebatePromptCreate,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Crea un nuevo debate comunitario activo (solo admin, instructor o reviewer)."""
    if not user.has_any_role({"admin", "instructor", "reviewer"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo administradores, instructores o revisores pueden crear debates",
        )
    return EvaluationRepository.create_debate(db, payload.topic.strip(), payload.question_text.strip())


@router.delete("/answers/{answer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_debate_answer(
    answer_id: str,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Elimina una respuesta de debate (propietario o moderador)."""
    ans = EvaluationRepository.get_debate_answer_by_id(db, answer_id)
    if not ans:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Respuesta no encontrada")
    if ans.user_ref != user.user_ref and not user.has_any_role({"admin", "instructor", "reviewer"}):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No autorizado para eliminar esta respuesta")
    EvaluationRepository.delete_debate_answer(db, answer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
