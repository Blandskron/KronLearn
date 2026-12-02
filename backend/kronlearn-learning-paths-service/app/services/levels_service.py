"""Lógica de progresión por curso, evaluación en servidor y emisión de certificados."""

from datetime import datetime, timezone
import logging

import httpx
from fastapi import HTTPException, status
from kronlearn_shared.contracts import CourseBlueprint
from kronlearn_shared.observability import get_trace_id
from kronlearn_shared.security import AuthUser
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.level import Course, CourseLevel
from app.repositories.levels_repo import LevelsRepository
from app.schemas.level import (
    CourseCreateIn,
    CourseTreeOut,
    EvaluateLevelIn,
    EvaluateLevelOut,
    LevelNodeOut,
    LevelSeedIn,
    QuestionSeedIn,
)

logger = logging.getLogger(__name__)


class LevelsService:
    @staticmethod
    def _headers(token: str | None = None, api_key: str | None = None) -> dict[str, str]:
        headers: dict[str, str] = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if api_key:
            headers["X-API-KEY"] = api_key
        trace_id = get_trace_id()
        if trace_id:
            headers["X-Trace-ID"] = trace_id
        return headers

    @classmethod
    def materialize_blueprint(cls, db: Session, user_ref: str, blueprint: CourseBlueprint) -> Course:
        has_rubrics_table = inspect(db.get_bind()).has_table("rubrics")
        levels_in: list[LevelSeedIn] = []
        order = 1
        for mod in sorted(blueprint.modules, key=lambda m: m.order):
            for lvl in sorted(mod.levels, key=lambda item: item.order):
                if has_rubrics_table and lvl.rubric and lvl.rubric.rubric_id:
                    db.execute(
                        text(
                            "INSERT INTO rubrics (id, title, passing_threshold, evaluation_methodology, created_at) "
                            "VALUES (:id, :title, :passing_threshold, :evaluation_methodology, :created_at) "
                            "ON CONFLICT (id) DO NOTHING"
                        ),
                        {
                            "id": lvl.rubric.rubric_id,
                            "title": lvl.rubric.title,
                            "passing_threshold": lvl.rubric.passing_threshold,
                            "evaluation_methodology": lvl.rubric.evaluation_methodology,
                            "created_at": datetime.now(timezone.utc),
                        },
                    )
                obj = lvl.learning_objectives[0] if lvl.learning_objectives else lvl.title
                starter_q = QuestionSeedIn(
                    prompt=f"¿Cuál es el enfoque principal del nivel '{lvl.title}'?",
                    options={
                        "A": obj,
                        "B": "Memorización sin práctica",
                        "C": "Omitir la retroalimentación formativa",
                    },
                    correct_option="A",
                    explanation=f"El objetivo central de este nivel es: {obj}.",
                )
                levels_in.append(
                    LevelSeedIn(
                        order_index=order,
                        title=f"{mod.title}: {lvl.title}",
                        learning_objectives=lvl.learning_objectives,
                        passing_threshold=lvl.rubric.passing_threshold,
                        rubric_id=lvl.rubric.rubric_id,
                        questions=[starter_q],
                    )
                )
                order += 1
        if not levels_in:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El blueprint no contiene niveles para materializar",
            )
        return LevelsRepository.create_course(
            db,
            user_ref,
            CourseCreateIn(
                topic=blueprint.topic,
                title=blueprint.title,
                description=blueprint.description,
                levels=levels_in,
            ),
        )

    @staticmethod
    def list_user_courses_tree(db: Session, user_ref: str) -> list[CourseTreeOut]:
        """Calcula desbloqueo secuencial POR CURSO (nunca global)."""
        courses = LevelsRepository.list_courses_for_user(db, user_ref)
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)

        trees: list[CourseTreeOut] = []
        for course in courses:
            sorted_levels = sorted(course.levels, key=lambda item: item.order_index)
            previous_passed = True  # El nivel 1 de CADA curso siempre inicia desbloqueado
            nodes: list[LevelNodeOut] = []
            all_passed = bool(sorted_levels)

            for lvl in sorted_levels:
                prog = progress_map.get(lvl.id)
                passed = bool(prog and prog.passed)
                locked = not previous_passed
                nodes.append(
                    LevelNodeOut(
                        id=lvl.id,
                        order_index=lvl.order_index,
                        title=lvl.title,
                        passing_threshold=lvl.passing_threshold,
                        status=prog.status if prog else ("locked" if locked else "unlocked"),
                        passed=passed,
                        locked=locked,
                        score=prog.score if prog else None,
                    )
                )
                previous_passed = passed
                if not passed:
                    all_passed = False

            trees.append(
                CourseTreeOut(
                    course_id=course.id,
                    topic=course.topic,
                    title=course.title,
                    completed=all_passed,
                    levels=nodes,
                )
            )
        return trees

    @classmethod
    async def _award_points(cls, user_ref: str, points: int, reason: str) -> None:
        settings = get_settings()
        if not settings.IA_LEVELS_TOKEN:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(
                    f"{settings.GAMIFICATION_URL}/api/v1/gamification/points/add-internal",
                    json={"user_ref": user_ref, "points": points, "reason": reason},
                    headers=cls._headers(api_key=settings.IA_LEVELS_TOKEN),
                )
        except Exception as exc:
            logger.warning("No se pudo otorgar puntos: %s", exc)

    @classmethod
    async def _issue_certificate(cls, user: AuthUser, course: Course) -> str | None:
        settings = get_settings()
        student_name = user.username or user.email or user.user_ref
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.post(
                    f"{settings.CERTIFICATES_URL}/certificates/",
                    json={
                        "student_name": student_name,
                        "course_name": course.title,
                        "topic": course.topic,
                    },
                    headers=cls._headers(token=user.raw_token, api_key=settings.IA_LEVELS_TOKEN),
                )
                if r.status_code in (200, 201):
                    return r.json().get("certificate_code")
        except Exception as exc:
            logger.warning("No se pudo emitir certificado: %s", exc)
        return None

    @classmethod
    def ensure_level_accessible(cls, db: Session, user_ref: str, level: CourseLevel) -> dict:
        """Verifica propiedad del curso y desbloqueo secuencial de niveles previos."""
        if level.course.user_ref != user_ref:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este nivel")
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
        for prior in level.course.levels:
            if prior.order_index < level.order_index:
                prior_prog = progress_map.get(prior.id)
                if not (prior_prog and prior_prog.passed):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Nivel bloqueado: completa los niveles anteriores primero",
                    )
        return progress_map

    @classmethod
    async def evaluate_level(cls, db: Session, user: AuthUser, payload: EvaluateLevelIn) -> EvaluateLevelOut:
        """Evalúa respuestas contra la clave real almacenada en BD (nunca del cliente)."""
        settings = get_settings()
        level: CourseLevel | None = LevelsRepository.get_level_with_questions(db, payload.level_id)
        if not level:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nivel no encontrado")
        prior_progress_map = cls.ensure_level_accessible(db, user.user_ref, level)
        if not level.questions:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El nivel no tiene preguntas")

        key_by_qid = {q.id: q.correct_option.strip().upper() for q in level.questions}
        submitted_by_qid: dict[str, str] = {}
        for ans in payload.answers:
            if ans.question_id in submitted_by_qid:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se permiten respuestas duplicadas para la misma pregunta",
                )
            submitted_by_qid[ans.question_id] = ans.selected_option.strip().upper()

        correct_count = sum(
            1 for qid, expected in key_by_qid.items() if submitted_by_qid.get(qid) == expected
        )

        score = round((correct_count / len(level.questions)) * 100.0, 2)
        passed = score >= level.passing_threshold
        was_already_passed = bool(prior_progress_map.get(level.id) and prior_progress_map[level.id].passed)
        feedback = (
            f"¡Nivel '{level.title}' superado con {score:.1f}%!"
            if passed
            else f"Obtuviste {score:.1f}% (requerido: {level.passing_threshold:.1f}%). Repasa y vuelve a intentarlo."
        )

        LevelsRepository.upsert_level_progress(
            db=db,
            user_ref=user.user_ref,
            course_id=level.course_id,
            level_id=level.id,
            score=score,
            passed=passed,
            feedback=feedback,
        )

        if passed and not was_already_passed:
            await cls._award_points(user.user_ref, settings.POINTS_PER_LEVEL, f"Nivel completado: {level.title}")

        progress_map = LevelsRepository.get_user_progress_map(db, user.user_ref)
        course_completed = all(
            bool(progress_map.get(lvl.id) and progress_map[lvl.id].passed) for lvl in level.course.levels
        )

        certificate_code: str | None = None
        if course_completed:
            completion, is_new = LevelsRepository.get_or_create_course_completion(
                db, user.user_ref, level.course_id
            )
            if is_new:
                await cls._award_points(
                    user.user_ref, settings.POINTS_COURSE_BONUS, f"Curso completado: {level.course.title}"
                )
            if not completion.certificate_code:
                certificate_code = await cls._issue_certificate(user, level.course)
                if certificate_code:
                    LevelsRepository.get_or_create_course_completion(
                        db, user.user_ref, level.course_id, certificate_code=certificate_code
                    )
            else:
                certificate_code = completion.certificate_code

        return EvaluateLevelOut(
            level_id=level.id,
            course_id=level.course_id,
            score=score,
            threshold=level.passing_threshold,
            passed=passed,
            course_completed=course_completed,
            feedback=feedback,
            certificate_code=certificate_code,
        )
