"""Rutas REST v1 de learning-paths: cursos, niveles, evaluación y operaciones internas."""

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response, status
from kronlearn_shared.contracts import LevelApprovalContract, LevelApprovalResultContract
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import AuthUser, get_current_user, require_service
from app.db.session import get_db
from app.repositories.levels_repo import LevelsRepository
from app.schemas.level import (
    CourseTreeOut,
    EvaluateLevelIn,
    EvaluateLevelOut,
    LearningProgressSummaryOut,
    MaterializeCourseIn,
    QuestionPublicOut,
    QuestionRegenOut,
    SyncRetryOut,
)
from app.services.activities_sync import ActivitiesSync
from app.services.common import problem
from app.services.course_builder import CourseBuilder
from app.services.evaluation import LevelEvaluationService
from app.services.progress import ProgressService
from app.services.question_generation import QuestionRegenerator

router = APIRouter(tags=["levels"])


def tree_of(db: Session, user_ref: str, course_id: str) -> CourseTreeOut:
    """Árbol de un curso del estudiante (lo usan también las rutas del catálogo)."""
    return next(t for t in ProgressService.list_user_courses_tree(db, user_ref) if t.course_id == course_id)


@router.post(
    "/levels/courses/materialize",
    response_model=CourseTreeOut,
    status_code=status.HTTP_201_CREATED,
    responses={200: {"description": "El curso ya estaba materializado (idempotente)"}},
)
async def materialize_course(
    payload: MaterializeCourseIn,
    response: Response,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Materializa un curso diseñado por curriculum con su mismo id. El blueprint se pide a curriculum."""
    blueprint = await CourseBuilder.fetch_blueprint(user, payload.course_id)
    course, created = await CourseBuilder.materialize(db, user.user_ref, blueprint)
    if created:
        try:
            ActivitiesSync.prepare(course, blueprint)
            db.commit()
        except IntegrityError:
            # Otra petición materializó el mismo curso mientras se generaban las preguntas: gana la primera.
            db.rollback()
            course = CourseBuilder.existing_course(db, user.user_ref, payload.course_id)
            if course is None:
                raise
            created = False
    if created:
        await ActivitiesSync.push(db, course)
    else:
        response.status_code = status.HTTP_200_OK
    return tree_of(db, user.user_ref, course.id)


@router.get("/levels/me", response_model=list[CourseTreeOut])
def get_my_courses(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return ProgressService.list_user_courses_tree(db, user.user_ref)


@router.get("/levels/me/summary", response_model=LearningProgressSummaryOut)
def get_my_progress_summary(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    """Conteos de cursos, niveles y certificados para otros servicios (activities)."""
    return ProgressService.progress_summary(db, user.user_ref)


@router.get("/levels/{level_id}/questions", response_model=list[QuestionPublicOut])
def get_level_questions(
    level_id: str,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    level = LevelsRepository.get_level_with_questions(db, level_id)
    if not level:
        raise problem(status.HTTP_404_NOT_FOUND, "level_not_found", "Nivel no encontrado")
    ProgressService.ensure_level_accessible(db, user.user_ref, level)
    return level.questions


@router.post("/levels/evaluate", response_model=EvaluateLevelOut)
async def evaluate_level(
    payload: EvaluateLevelIn,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await LevelEvaluationService.evaluate_level(db, user, payload, background=background)


@router.post("/levels/internal/levels/{level_id}/approve", response_model=LevelApprovalResultContract)
def approve_level(
    level_id: str,
    approval: LevelApprovalContract,
    db: Session = Depends(get_db),
    caller: str = Depends(require_service(lambda: get_settings().level_approval_services)),
):
    """Aprobación pedagógica de un nivel; solo servicios de LEVEL_APPROVAL_ALLOWED_SERVICES (curriculum)."""
    return ProgressService.approve_level(db, level_id, approval, caller)


@router.post("/levels/internal/sync/retry", response_model=SyncRetryOut)
async def retry_activity_syncs(
    db: Session = Depends(get_db),
    _caller: str = Depends(require_service(lambda: get_settings().sync_retry_services)),
):
    """Reenvía a activities los cursos con sincronización pendiente o fallida (SYNC_RETRY_ALLOWED_SERVICES)."""
    return await ActivitiesSync.retry_pending(db)


@router.post("/levels/internal/questions/regenerate", response_model=QuestionRegenOut)
async def regenerate_backup_questions(
    limit: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _caller: str = Depends(require_service(lambda: get_settings().question_regen_services)),
):
    """Regenera con evaluation los niveles de respaldo que nadie rindió (QUESTION_REGEN_ALLOWED_SERVICES)."""
    return await QuestionRegenerator.regenerate_pending(db, limit)
