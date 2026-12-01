"""Rutas REST v1 para COACHING (Chat conversacional + Coach/Feedback/Fatiga)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.schemas.coaching import (
    ChatContinueRequest,
    ChatInitRequest,
    ChatResponse,
    CoachRequest,
    CoachResponse,
    FatigueEventRequest,
    FatigueEventResponse,
    FeedbackRequest,
    FeedbackResponse,
)
from app.services.coaching_service import CoachingService

chat_router = APIRouter(prefix="/chat", tags=["coaching-chat"])
coaching_router = APIRouter(prefix="/coaching", tags=["coaching-acompanamiento"])


@chat_router.post("/init", response_model=ChatResponse)
async def chat_init(
    payload: ChatInitRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    default_name = user.username or user.email or "Estudiante"
    return await CoachingService.init_chat(db, user.user_ref, default_name, payload)


@chat_router.post("/continue", response_model=ChatResponse)
async def chat_continue(
    payload: ChatContinueRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await CoachingService.continue_chat(db, user.user_ref, payload)


@coaching_router.post("/coach", response_model=CoachResponse)
def coaching_coach(
    payload: CoachRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return CoachingService.coach(db, user.user_ref, payload)


@coaching_router.post("/feedback", response_model=FeedbackResponse)
def coaching_feedback(
    payload: FeedbackRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return CoachingService.submit_feedback(db, user.user_ref, payload)


@coaching_router.get("/feedback/{module_id}", response_model=FeedbackResponse)
def get_coaching_feedback(
    module_id: str,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return CoachingService.get_feedback(db, user.user_ref, module_id)


@coaching_router.post("/fatigue-events", response_model=FatigueEventResponse)
def coaching_fatigue(
    payload: FatigueEventRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return CoachingService.evaluate_fatigue(db, user.user_ref, payload)
