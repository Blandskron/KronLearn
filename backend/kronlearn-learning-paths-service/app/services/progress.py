"""Progreso del estudiante: árbol de cursos, resumen, acceso a niveles y aprobación pedagógica.

Las lecturas no escriben: el árbol y el resumen solo consultan.
"""

import logging

from fastapi import status
from kronlearn_shared.contracts import LevelApprovalContract, LevelApprovalResultContract
from sqlalchemy.orm import Session

from app.core.metrics import LEVEL_APPROVALS
from app.models.level import CourseLevel
from app.repositories.catalog_repo import CatalogRepository
from app.repositories.levels_repo import LevelsRepository
from app.schemas.level import CourseTreeOut, LearningProgressSummaryOut, LevelNodeOut
from app.services.common import course_source, is_certifiable, problem, question_source

logger = logging.getLogger(__name__)


class ProgressService:
    @classmethod
    def list_user_courses_tree(cls, db: Session, user_ref: str) -> list[CourseTreeOut]:
        """Árbol de cursos con un estado por nivel. Solo lee. Desbloqueo secuencial POR CURSO (nunca global)."""
        courses = LevelsRepository.list_courses_for_user(db, user_ref)
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
        completions = LevelsRepository.get_completions_map(db, user_ref)
        reviews = CatalogRepository.reviews_of_user(db, user_ref)

        trees: list[CourseTreeOut] = []
        for course in courses:
            previous_passed = True  # El nivel 1 de CADA curso siempre inicia disponible
            nodes: list[LevelNodeOut] = []
            for lvl in sorted(course.levels, key=lambda item: item.order_index):
                prog = progress_map.get(lvl.id)
                if prog and prog.passed:
                    state = "passed"
                elif not previous_passed:
                    state = "locked"
                elif prog:
                    state = "in_progress"
                else:
                    state = "available"
                nodes.append(
                    LevelNodeOut(
                        id=lvl.id,
                        order_index=lvl.order_index,
                        title=lvl.title,
                        passing_threshold=lvl.passing_threshold,
                        state=state,
                        best_score=prog.score if prog else None,
                    )
                )
                previous_passed = state == "passed"
            completion = completions.get(course.id)
            review = reviews.get(course.id)
            trees.append(
                CourseTreeOut(
                    course_id=course.id,
                    topic=course.topic,
                    title=course.title,
                    description=course.description or "",
                    source=course_source(course),
                    question_source=question_source(course),
                    certifiable=is_certifiable(course),
                    completed=bool(nodes) and all(n.state == "passed" for n in nodes),
                    completed_at=completion.completed_at if completion else None,
                    certificate_code=completion.certificate_code if completion else None,
                    certificate_review=review.status if review else None,
                    certificate_review_note=(review.note or None) if review and review.status == "rejected" else None,
                    levels=nodes,
                )
            )
        return trees

    @classmethod
    def progress_summary(cls, db: Session, user_ref: str) -> LearningProgressSummaryOut:
        """Conteos para otros servicios; no lee niveles ni escribe (a diferencia del árbol)."""
        courses = LevelsRepository.list_courses_for_user(db, user_ref)
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
        completions = LevelsRepository.get_completions_map(db, user_ref)
        levels_total = sum(len(c.levels) for c in courses)
        levels_passed = sum(1 for c in courses for lvl in c.levels if progress_map.get(lvl.id) and progress_map[lvl.id].passed)
        courses_completed = sum(
            1 for c in courses if c.levels and all(progress_map.get(lvl.id) and progress_map[lvl.id].passed for lvl in c.levels)
        )
        return LearningProgressSummaryOut(
            user_ref=user_ref,
            courses_total=len(courses),
            courses_completed=courses_completed,
            levels_total=levels_total,
            levels_passed=levels_passed,
            certificates=sum(1 for c in completions.values() if c.certificate_code),
        )

    @classmethod
    def approve_level(
        cls, db: Session, level_id: str, approval: LevelApprovalContract, caller: str
    ) -> LevelApprovalResultContract:
        """Aprobación pedagógica: marca el nivel como aprobado para el estudiante y devuelve el siguiente.

        Idempotente. No otorga puntos (no es un intento del estudiante) y deja constancia de quién aprobó.
        """
        level = LevelsRepository.get_level_with_questions(db, level_id)
        if not level or level.course.user_ref != approval.user_ref:
            raise problem(status.HTTP_404_NOT_FOUND, "level_not_found", "El nivel no existe para ese estudiante")
        current = LevelsRepository.get_user_progress_map(db, approval.user_ref).get(level.id)
        score = max(level.passing_threshold, current.score if current else 0.0)
        reviewer = f", revisor {approval.reviewer_ref}" if approval.reviewer_ref else ""
        LevelsRepository.upsert_level_progress(
            db=db,
            user_ref=approval.user_ref,
            course_id=level.course_id,
            level_id=level.id,
            score=score,
            passed=True,
            feedback=f"Nivel aprobado por revisión pedagógica ({caller}{reviewer}).",
        )
        LEVEL_APPROVALS.inc(service=caller)
        logger.info("Nivel aprobado por revisión pedagógica (servicio=%s, nivel=%s)", caller, level.id)
        ordered = sorted(level.course.levels, key=lambda lv: lv.order_index)
        following = [lv for lv in ordered if lv.order_index > level.order_index]
        return LevelApprovalResultContract(
            level_id=level.id, user_ref=approval.user_ref, next_level_id=following[0].id if following else None
        )

    @classmethod
    def ensure_level_accessible(cls, db: Session, user_ref: str, level: CourseLevel) -> dict:
        """Verifica propiedad del curso y desbloqueo secuencial de niveles previos."""
        if level.course.user_ref != user_ref:
            raise problem(status.HTTP_403_FORBIDDEN, "level_forbidden", "No tienes acceso a este nivel")
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
        for prior in level.course.levels:
            if prior.order_index < level.order_index:
                prior_prog = progress_map.get(prior.id)
                if not (prior_prog and prior_prog.passed):
                    raise problem(
                        status.HTTP_403_FORBIDDEN,
                        "level_locked",
                        "Nivel bloqueado: completa los niveles anteriores primero",
                    )
        return progress_map
