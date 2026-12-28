"""Rutas REST v1 para KRONLEARN-CHALLENGES-SERVICE."""

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limiter import challenge_score_limiter, challenge_send_limiter
from app.core.security import AuthUser, get_current_user, require_internal_api_key
from app.db.session import get_db
from app.repositories.challenge_repository import ChallengeRepository
from app.schemas.challenge import (
    AvailableChallengesOut,
    ChallengeDuelScoreOut,
    ChallengeOut,
    ChallengeRoleFilterLiteral,
    ChallengeScoreSubmitIn,
    ChallengeSendIn,
    ChallengeStatusIn,
    ChallengeStatusLiteral,
    WeeklyLeagueEntryOut,
)
from app.services.challenge_service import ChallengeService

router = APIRouter(prefix="/challenges", tags=["challenges"])


@router.get("/available", response_model=AvailableChallengesOut)
async def get_available_challenges(user: AuthUser = Depends(get_current_user)):
    return await ChallengeService.get_available(user)


@router.post("/send", response_model=ChallengeOut, status_code=status.HTTP_201_CREATED)
async def send_challenge(
    payload: ChallengeSendIn,
    request: Request,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    settings = get_settings()
    client_ip = challenge_send_limiter.extract_client_ip(request)
    challenge_send_limiter.check(
        f"send:{user.user_ref}:{client_ip}",
        limit=settings.CHALLENGE_SEND_RATE_LIMIT,
        window_seconds=settings.CHALLENGE_SEND_RATE_WINDOW_SECONDS,
    )
    return await ChallengeService.send_challenge(db, user, payload)


@router.patch("/{challenge_id}/status", response_model=ChallengeOut)
async def update_challenge_status(
    challenge_id: str,
    payload: ChallengeStatusIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await ChallengeService.update_status(db, user, challenge_id, payload.status)


@router.get("/me", response_model=list[ChallengeOut])
def get_my_challenges(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: ChallengeStatusLiteral | None = Query(default=None, alias="status"),
    role: ChallengeRoleFilterLiteral = Query(default="all"),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return ChallengeRepository.list_for_user(
        db,
        user.user_ref,
        limit=limit,
        offset=offset,
        status_filter=status_filter,
        role=role,
    )


@router.post("/{challenge_id}/submit-score", response_model=ChallengeDuelScoreOut)
async def submit_duel_score(
    challenge_id: str,
    payload: ChallengeScoreSubmitIn,
    request: Request,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    settings = get_settings()
    client_ip = challenge_score_limiter.extract_client_ip(request)
    challenge_score_limiter.check(
        f"score:{user.user_ref}:{client_ip}",
        limit=settings.CHALLENGE_SCORE_RATE_LIMIT,
        window_seconds=settings.CHALLENGE_SCORE_RATE_WINDOW_SECONDS,
    )
    return await ChallengeService.submit_duel_score(db, user, challenge_id, payload)


@router.get("/leagues/weekly", response_model=list[WeeklyLeagueEntryOut])
async def get_weekly_league(
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    hidden = await ChallengeService.hidden_league_handles()
    return ChallengeService.get_weekly_league(db, limit=limit, viewer_ref=user.user_ref, hidden_handles=hidden)


@router.post("/internal/erasure/{user_ref}")
def erase_user_challenges_data(
    user_ref: str,
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_internal_api_key),
):
    """GDPR Art. 17: seudonimiza referencias y redacta mensajes personales del usuario."""
    return ChallengeService.erase_user_data(db, user_ref)
