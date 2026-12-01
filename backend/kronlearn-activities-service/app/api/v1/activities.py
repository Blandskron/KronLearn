"""Rutas REST v1 para Actividades y Progreso."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.schemas.activity import (
    AchievementsOut,
    ActivityCreate,
    ActivityOut,
    CertificateIssueOut,
    ProgressIn,
    ProgressOut,
    ProgressSummaryOut,
)
from app.services.activity_service import ActivityService

router = APIRouter(prefix="/activities", tags=["activities"])


@router.get("/progress-summary", response_model=ProgressSummaryOut)
async def get_progress_summary(user: AuthUser = Depends(get_current_user)):
    return await ActivityService.get_progress_summary(user)


@router.get("/achievements", response_model=AchievementsOut)
async def list_achievements(user: AuthUser = Depends(get_current_user)):
    return await ActivityService.get_achievements(user)


@router.post("/achievements/{level}/issue", response_model=CertificateIssueOut)
async def issue_certificate_for_level(level: int, user: AuthUser = Depends(get_current_user)):
    return await ActivityService.issue_achievement_certificate(user, level)


@router.post("/", response_model=ActivityOut, status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    return ActivityService.create_activity(db, payload)


@router.get("/{activity_id}", response_model=ActivityOut)
def get_activity_detail(
    activity_id: str,
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    return ActivityService.get_activity_or_404(db, activity_id)


@router.post("/{activity_id}/progress", response_model=ProgressOut)
def post_activity_progress(
    activity_id: str,
    payload: ProgressIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return ActivityService.submit_progress(db, user.user_ref, activity_id, payload)
