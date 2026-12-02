"""Rutas REST v1 para Motor de Perfilamiento (Perfilamiento y Diagnóstico Universal)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from kronlearn_shared.contracts import LearnerProfile
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user, get_internal_api_key_dep
from app.db.session import get_db
from app.repositories.profile_repo import ProfileRepository
from app.schemas.profile import (
    DiagnosticAnswersRequest,
    ProfileFeedbackResponse,
    ProfileInitRequest,
    ProfileInitResponse,
    UpdateFromIARequest,
)
from app.services.profile_service import ProfileAIService

router = APIRouter(prefix="/profile", tags=["profile-profiling-engine"])


@router.post("/init", response_model=ProfileInitResponse, status_code=status.HTTP_201_CREATED)
async def init_profile(
    payload: ProfileInitRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await ProfileAIService.init_profile(db, user.user_ref, payload)


@router.post("/answers", response_model=ProfileFeedbackResponse)
async def submit_diagnostic_answers(
    payload: DiagnosticAnswersRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await ProfileAIService.submit_answers(db, user.user_ref, payload)


@router.get("/me", response_model=LearnerProfile)
def get_my_profile(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return ProfileAIService.get_my_profile(db, user.user_ref)


@router.patch("/update-from-ia", response_model=LearnerProfile)
def update_profile_from_ia(
    payload: UpdateFromIARequest,
    db: Session = Depends(get_db),
    _api_key: str = Depends(get_internal_api_key_dep()),
):
    return ProfileAIService.update_from_ia(db, payload)


@router.get("/outbox/pending")
def list_pending_outbox(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _api_key: str = Depends(get_internal_api_key_dep()),
):
    rows = ProfileRepository.list_pending_outbox(db, limit=limit, offset=offset)
    return [
        {
            "id": r.id,
            "event_type": r.event_type,
            "aggregate_id": r.aggregate_id,
            "trace_id": r.trace_id,
            "payload": r.payload,
        }
        for r in rows
    ]


@router.post("/outbox/{event_id}/ack")
def ack_outbox_event(
    event_id: str,
    db: Session = Depends(get_db),
    _api_key: str = Depends(get_internal_api_key_dep()),
):
    event = ProfileRepository.ack_outbox_event(db, event_id, new_status="processed")
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evento outbox no encontrado")
    return {"id": event.id, "status": event.status}
