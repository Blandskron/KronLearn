"""Rutas REST v1 para KRONLEARN-LEVELS-SERVICE."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from kronlearn_shared.contracts import CourseBlueprint
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user, get_internal_api_key_dep
from app.db.session import get_db
from app.repositories.levels_repo import LevelsRepository
from app.schemas.level import (
    CourseCreateIn,
    CourseTreeOut,
    EvaluateLevelIn,
    EvaluateLevelOut,
    QuestionPublicOut,
)
from app.services.levels_service import LevelsService

router = APIRouter(tags=["levels"])


@router.post("/levels/courses", response_model=CourseTreeOut, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreateIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    course = LevelsRepository.create_course(db, user.user_ref, payload)
    trees = LevelsService.list_user_courses_tree(db, user.user_ref)
    return next(t for t in trees if t.course_id == course.id)


@router.post("/levels/courses/materialize", response_model=CourseTreeOut, status_code=status.HTTP_201_CREATED)
async def materialize_course_blueprint(
    blueprint: CourseBlueprint,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    course = LevelsService.materialize_blueprint(db, user.user_ref, blueprint)
    await LevelsService.sync_course_artifacts_to_activities(course, blueprint)
    trees = LevelsService.list_user_courses_tree(db, user.user_ref)
    return next(t for t in trees if t.course_id == course.id)


@router.get("/levels/me", response_model=list[CourseTreeOut])
def get_my_courses(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    return LevelsService.list_user_courses_tree(db, user.user_ref)


@router.get("/certificaciones")
def list_certifications_compat(
    segmento: str = Query("alfa", deprecated=True, max_length=16),
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    """Cursos del estudiante con sus niveles. `segmento` es heredado: no filtra y solo se devuelve tal cual."""
    trees = LevelsService.list_user_courses_tree(db, user.user_ref)
    certificaciones = [
        {
            "id": t.course_id,
            "nombre": t.title,
            "segmento": segmento.capitalize(),
            "descripcion": t.topic,
            "superado": t.completed,
            "bloqueado": False,
            "niveles": [
                {
                    "id": lvl.id,
                    "nombre": lvl.title,
                    "descripcion": None,
                    "orden": lvl.order_index,
                    "superado": lvl.passed,
                    "bloqueado": lvl.locked,
                }
                for lvl in t.levels
            ],
        }
        for t in trees
    ]
    return {"segmento": segmento, "certificaciones": certificaciones}


@router.get("/levels/{level_id}/questions", response_model=list[QuestionPublicOut])
def get_level_questions(
    level_id: str,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    level = LevelsRepository.get_level_with_questions(db, level_id)
    if not level:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nivel no encontrado")
    LevelsService.ensure_level_accessible(db, user.user_ref, level)
    return LevelsService.ensure_min_questions(db, level)


@router.post("/levels/evaluate", response_model=EvaluateLevelOut)
async def evaluate_level(
    payload: EvaluateLevelIn,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
):
    return await LevelsService.evaluate_level(db, user, payload)



class GenerateNextLevelIn(BaseModel):
    level_id: str | None = None


@router.post("/levels/{user_ref}/generate-next", status_code=status.HTTP_202_ACCEPTED)
def trigger_next_level(
    user_ref: str,
    payload: GenerateNextLevelIn | None = None,
    db: Session = Depends(get_db),
    _api_key: str = Depends(get_internal_api_key_dep()),
):
    courses = LevelsRepository.list_courses_for_user(db, user_ref)
    progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
    approved_level_id = payload.level_id if payload else None
    unlocked_level_id: str | None = None

    if approved_level_id:
        for course in courses:
            ordered_levels = sorted(course.levels, key=lambda lv: lv.order_index)
            for idx, lvl in enumerate(ordered_levels):
                if lvl.id == approved_level_id:
                    LevelsRepository.upsert_level_progress(
                        db=db,
                        user_ref=user_ref,
                        course_id=course.id,
                        level_id=lvl.id,
                        score=100.0,
                        passed=True,
                        feedback="Nivel aprobado por revisión pedagógica.",
                    )
                    if idx + 1 < len(ordered_levels):
                        unlocked_level_id = ordered_levels[idx + 1].id
                    break
            if unlocked_level_id:
                break

    if not unlocked_level_id:
        for course in courses:
            ordered_levels = sorted(course.levels, key=lambda lv: lv.order_index)
            for lvl in ordered_levels:
                prog = progress_map.get(lvl.id)
                if not (prog and prog.passed):
                    unlocked_level_id = lvl.id
                    break
            if unlocked_level_id:
                break

    return {
        "status": "accepted",
        "user_ref": user_ref,
        "courses_count": len(courses),
        "unlocked_level_id": unlocked_level_id,
    }
