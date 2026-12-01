"""Rutas REST v1 para KRONLEARN-CHALLENGES-SERVICE."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.repositories.challenge_repository import ChallengeRepository
from app.schemas.challenge import (
    AvailableChallengesOut,
    ChallengeOut,
    ChallengeSendIn,
    ChallengeStatusIn,
)
from app.services.challenge_service import ChallengeService

router = APIRouter(prefix="/challenges", tags=["challenges"])


@router.get("/available", response_model=AvailableChallengesOut)
async def get_available_challenges(user: AuthUser = Depends(get_current_user)):
    return await ChallengeService.get_available(user)


@router.post("/send", response_model=ChallengeOut, status_code=status.HTTP_201_CREATED)
async def send_challenge(
    payload: ChallengeSendIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await ChallengeService.send_challenge(db, user, payload)


@router.patch("/{challenge_id}/status", response_model=ChallengeOut)
def update_challenge_status(
    challenge_id: str,
    payload: ChallengeStatusIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return ChallengeService.update_status(db, user, challenge_id, payload.status)


@router.get("/me", response_model=list[ChallengeOut])
def get_my_challenges(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return ChallengeRepository.list_for_user(db, user.user_ref)
