"""Rutas REST v1 para Actividades y Progreso."""

from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from kronlearn_shared.contracts import ActivityBatchSyncIn
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user, require_internal_or_admin
from app.db.session import get_db
from app.schemas.activity import (
    AchievementsOut,
    ActivityBatchSyncOut,
    ActivityCreate,
    ActivityOut,
    ActivityWithProgressOut,
    CertificateIssueOut,
    ProgressIn,
    ProgressOut,
    ProgressSummaryOut,
)
from app.services.activity_service import ActivityService
from app.services.clients import ServiceClients

router = APIRouter(prefix="/activities", tags=["activities"])


@router.get("/progress-summary", response_model=ProgressSummaryOut)
async def get_progress_summary(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await ActivityService.get_progress_summary(db, user)


@router.get("/achievements", response_model=AchievementsOut)
async def list_achievements(user: AuthUser = Depends(get_current_user)):
    return await ActivityService.get_achievements(user)


@router.post("/achievements/{level}/claim", response_model=CertificateIssueOut)
@router.post("/achievements/{level}/issue", response_model=CertificateIssueOut, deprecated=True)
async def claim_achievement_badge(level: int, user: AuthUser = Depends(get_current_user)):
    return await ActivityService.issue_achievement_certificate(user, level)


@router.get("/progress/me", response_model=list[ProgressOut])
def list_my_activity_progress(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return ActivityService.list_my_progress(db, user.user_ref, limit=limit, offset=offset)


@router.post("/batch", response_model=ActivityBatchSyncOut, status_code=status.HTTP_201_CREATED)
def sync_activities_batch(
    payload: ActivityBatchSyncIn,
    db: Session = Depends(get_db),
    _actor: AuthUser = Depends(require_internal_or_admin),
):
    return ActivityService.sync_activities_batch(db, payload)


@router.get("/", response_model=list[ActivityWithProgressOut])
def list_activities(
    course_id: str | None = Query(default=None),
    level_id: str | None = Query(default=None),
    topic: str | None = Query(default=None),
    kind: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return ActivityService.list_activities_with_progress(
        db,
        user.user_ref,
        course_id=course_id,
        level_id=level_id,
        topic=topic,
        kind=kind,
        limit=limit,
        offset=offset,
    )


@router.post("/", response_model=ActivityOut, status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    db: Session = Depends(get_db),
    _actor: AuthUser = Depends(require_internal_or_admin),
):
    return ActivityService.create_activity(db, payload)


@router.get("/{activity_id}", response_model=ActivityOut)
def get_activity_detail(
    activity_id: str,
    db: Session = Depends(get_db),
    _user: AuthUser = Depends(get_current_user),
):
    return ActivityService.get_activity_or_404(db, activity_id)


@router.get("/{activity_id}/progress", response_model=ProgressOut | None)
def get_activity_progress(
    activity_id: str,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return ActivityService.get_activity_progress(db, user.user_ref, activity_id)


@router.post("/{activity_id}/progress", response_model=ProgressOut)
def post_activity_progress(
    activity_id: str,
    payload: ProgressIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    submission = ActivityService.submit_progress(db, user.user_ref, activity_id, payload)
    if submission.completed_now:
        # Después del commit: un fallo de gamificación nunca impide guardar el progreso.
        background_tasks.add_task(
            ServiceClients.post_study_event, user.user_ref, activity_id, datetime.now(timezone.utc)
        )
    return submission.progress
