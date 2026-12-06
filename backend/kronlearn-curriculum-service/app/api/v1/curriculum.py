"""Rutas REST v1 para Motor Curricular (Diseño de Cursos, Rutas y Revisión Pedagógica)."""

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response, status
from kronlearn_shared.contracts import CourseBlueprint, LearnerProfile
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user, verify_internal_api_key
from app.db.session import get_db
from app.repositories.curriculum_repo import CurriculumRepository
from app.schemas.curriculum import (
    ApproveLevelRequest,
    ApproveLevelResponse,
    CourseRecalibrationIn,
    CurriculumReviewOut,
    GenerateRouteRequest,
)
from app.services.curriculum_service import CurriculumAIService
from app.services.profile_source import external_ai_allowed, fetch_learner_profile

router = APIRouter(prefix="/curriculum", tags=["curriculum-engine"])


@router.post("/courses/design", response_model=CourseBlueprint, status_code=status.HTTP_201_CREATED)
async def design_course(
    _client_profile: dict | None = Body(default=None, description="Obsoleto: se ignora; se usa el perfil del servidor"),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Diseña el curso con el perfil que guarda learner-profile (409 si falta el perfil o el diagnóstico)."""
    profile = await fetch_learner_profile(user.raw_token or "")
    external = await external_ai_allowed(user.user_ref)
    return await CurriculumAIService.design_course(db, profile, external_allowed=external)


@router.post("/courses/recalibrate", response_model=CourseBlueprint, status_code=status.HTTP_201_CREATED)
async def recalibrate_course(
    payload: CourseRecalibrationIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Recalibra a partir de la señal de evaluación, sobre el perfil del servidor."""
    profile = await fetch_learner_profile(user.raw_token or "")
    external = await external_ai_allowed(user.user_ref)
    return await CurriculumAIService.recalibrate_course(
        db, profile, payload.evaluation_signal, external_allowed=external
    )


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
    external = await external_ai_allowed(user.user_ref)
    return await CurriculumAIService.design_course(db, profile, external_allowed=external)


@router.get("/courses/me", response_model=list[CourseBlueprint])
def list_my_courses(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    rows = CurriculumRepository.list_user_blueprints(db, user.user_ref, limit=limit, offset=offset)
    return [CourseBlueprint.model_validate(r.blueprint_payload) for r in rows]


@router.get("/courses/{course_id}", response_model=CourseBlueprint)
def get_my_course(
    course_id: str,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    row = CurriculumRepository.get_blueprint_by_id(db, course_id, user.user_ref)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Curso no encontrado")
    return CourseBlueprint.model_validate(row.blueprint_payload)


@router.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_course(
    course_id: str,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    deleted = CurriculumRepository.delete_blueprint(db, course_id, user.user_ref)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Curso no encontrado")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/reviews", response_model=list[CurriculumReviewOut])
def list_reviews(
    level_id: str | None = Query(default=None),
    user_ref: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    is_reviewer = user.has_any_role({"admin", "instructor", "reviewer"})
    effective_user_ref = user_ref if is_reviewer else user.user_ref
    return CurriculumRepository.list_reviews(
        db,
        level_id=level_id,
        user_ref=effective_user_ref,
        limit=limit,
        offset=offset,
    )


@router.patch("/levels/{level_id}/approve", response_model=ApproveLevelResponse)
async def approve_level(
    level_id: str,
    payload: ApproveLevelRequest,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    if not user.has_any_role({"admin", "instructor", "reviewer"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo administradores, instructores o revisores pueden aprobar niveles",
        )
    return await CurriculumAIService.review_level(db, level_id, payload, reviewer_ref=user.user_ref)


@router.get("/internal/privacy/export/{user_ref}")
def export_user_curriculum_data(
    user_ref: str,
    db: Session = Depends(get_db),
    _api_key: str = Depends(verify_internal_api_key),
):
    """Exportación DSAR interna (X-API-KEY) de blueprints y revisiones de un usuario."""
    return CurriculumRepository.export_user_data(db, user_ref)


@router.delete("/internal/privacy/erasure/{user_ref}")
def erase_user_curriculum_data(
    user_ref: str,
    db: Session = Depends(get_db),
    _api_key: str = Depends(verify_internal_api_key),
):
    """Supresión DSAR interna (X-API-KEY) de blueprints y revisiones de un usuario."""
    return CurriculumRepository.erase_user_data(db, user_ref)
