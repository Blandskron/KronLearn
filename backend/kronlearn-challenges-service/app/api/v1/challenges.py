"""Rutas REST v1 para KRONLEARN-CHALLENGES-SERVICE."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from kronlearn_shared.security import pseudonymize_ref
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.repositories.challenge_repository import ChallengeRepository
from app.schemas.challenge import (
    AvailableChallengesOut,
    ChallengeDuelScoreOut,
    ChallengeOut,
    ChallengeScoreSubmitIn,
    ChallengeSendIn,
    ChallengeStatusIn,
    WeeklyLeagueEntryOut,
)
from app.services.challenge_service import ChallengeService

router = APIRouter(prefix="/challenges", tags=["challenges"])
_DUEL_SCORES: dict[str, dict[str, float]] = {}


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
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return ChallengeRepository.list_for_user(db, user.user_ref, limit=limit, offset=offset)


@router.post("/{challenge_id}/submit-score", response_model=ChallengeDuelScoreOut)
def submit_duel_score(
    challenge_id: str,
    payload: ChallengeScoreSubmitIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    row = ChallengeRepository.get_by_id(db, challenge_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reto no encontrado")
    if user.user_ref not in (row.challenger_ref, row.challenged_ref):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No autorizado para este reto")
    if row.status not in ("accepted", "completed"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El reto debe estar aceptado")

    correct = min(payload.correct_answers, payload.total_questions)
    score = round((correct / payload.total_questions) * 100.0, 2)
    scores = _DUEL_SCORES.setdefault(challenge_id, {})
    scores[pseudonymize_ref(user.user_ref)] = score

    if len(scores) >= 2 and row.status == "accepted":
        row = ChallengeRepository.update_status(db, row, "completed")

    winner_handle = max(scores.items(), key=lambda item: item[1])[0] if len(scores) >= 2 else None
    return ChallengeDuelScoreOut(
        challenge_id=row.id,
        status=row.status,
        scores=scores,
        winner_handle=winner_handle,
    )


@router.get("/leagues/weekly", response_model=list[WeeklyLeagueEntryOut])
def get_weekly_league(
    limit: int = Query(default=20, ge=1, le=50),
    _user: AuthUser = Depends(get_current_user),
):
    totals: dict[str, dict[str, int]] = {}
    for scores in _DUEL_SCORES.values():
        winner = max(scores.items(), key=lambda item: item[1])[0] if len(scores) >= 2 else None
        for handle, score in scores.items():
            entry = totals.setdefault(handle, {"wins": 0, "points": 0})
            entry["points"] += int(round(score))
            if winner == handle:
                entry["wins"] += 1
    ordered = sorted(totals.items(), key=lambda item: (item[1]["points"], item[1]["wins"]), reverse=True)[:limit]
    return [
        WeeklyLeagueEntryOut(rank=idx, handle=handle, wins=stats["wins"], points=stats["points"])
        for idx, (handle, stats) in enumerate(ordered, start=1)
    ]
