"""Rutas REST v1 para Motor Curricular (Diseño de Cursos, Rutas y Revisión Pedagógica)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from kronlearn_shared.contracts import CourseBlueprint, LearnerProfile
from kronlearn_shared.orchestration import RecalibrationRequest
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user
from app.db.session import get_db
from app.repositories.curriculum_repo import CurriculumRepository
from app.schemas.curriculum import ApproveLevelRequest, ApproveLevelResponse, GenerateRouteRequest
from app.services.curriculum_service import CurriculumAIService

router = APIRouter(prefix="/curriculum", tags=["curriculum-curriculum-engine"])


@router.post("/courses/design", response_model=CourseBlueprint, status_code=status.HTTP_201_CREATED)
async def design_course(
    profile: LearnerProfile,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    profile.user_ref = user.user_ref
    return await CurriculumAIService.design_course(db, profile)


@router.post("/courses/recalibrate", response_model=CourseBlueprint, status_code=status.HTTP_201_CREATED)
async def recalibrate_course(
    payload: RecalibrationRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    payload.learner_profile.user_ref = user.user_ref
    return await CurriculumAIService.recalibrate_course(db, payload.learner_profile, payload.evaluation_signal)


@router.post("/routes/generate", response_model=CourseBlueprint, status_code=status.HTTP_201_CREATED)
async def generate_route(
    payload: GenerateRouteRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    profile = LearnerProfile(
        user_ref=user.user_ref,
        target_topic=payload.topic,
        learning_goals=payload.learning_goals,
        prior_knowledge_level=payload.prior_knowledge_level,
        pace=payload.pace,
        language=payload.language,
    )
    return await CurriculumAIService.design_course(db, profile)


@router.get("/courses/me")
def list_my_courses(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    rows = CurriculumRepository.list_user_blueprints(db, user.user_ref, limit=limit, offset=offset)
    return [r.blueprint_payload for r in rows]


@router.patch("/levels/{level_id}/approve", response_model=ApproveLevelResponse)
async def approve_level(
    level_id: str,
    payload: ApproveLevelRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    if payload.user_ref != user.user_ref and not (set(user.scopes) & {"admin", "reviewer"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No autorizado para aprobar niveles de otro usuario",
        )
    return await CurriculumAIService.review_level(db, level_id, payload)
