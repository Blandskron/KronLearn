"""Corrección de niveles, enfriamiento entre intentos, puntos y certificación.

- La clave se lee de la base, nunca del cliente; la respuesta revela acierto y explicación, no la letra.
- El enfriamiento cuenta los intentos de `level_attempts` en la última hora: se comparte entre réplicas.
- Puntos y certificado para cursos de blueprint y de catálogo (decisión D1) con el criterio objetivo (D3);
  en los de catálogo el certificado espera la revisión del instructor (Ciclo 5).
"""

import logging
import math
from datetime import datetime, timedelta, timezone

from fastapi import BackgroundTasks, status
from kronlearn_shared.contracts import (
    MIN_LESSONS_FOR_CERTIFICATE,
    MIN_QUESTIONS_PER_LEVEL,
    PointsAwardContract,
    PointsSourceLiteral,
    gamification_url,
)
from kronlearn_shared.security import AuthUser
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import ATTEMPT_COOLDOWNS, CERTIFICATES, LEVEL_ATTEMPTS
from app.models.level import Course, CourseLevel
from app.repositories.levels_repo import LevelsRepository
from app.schemas.level import EvaluateLevelIn, EvaluateLevelOut, QuestionResultOut
from app.services.catalog import CertificateReviewService
from app.services.certification import issue_certificate
from app.services.common import (
    SOURCE_CATALOG,
    course_source,
    http_client,
    internal_auth,
    non_certifiable_reason,
    problem,
)
from app.services.progress import ProgressService

logger = logging.getLogger(__name__)

COOLDOWN_WINDOW = timedelta(hours=1)


def _aware(moment: datetime) -> datetime:
    """SQLite devuelve fechas sin zona; se interpretan como UTC (así se guardan)."""
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


class LevelEvaluationService:
    @staticmethod
    def check_attempt_allowed(db: Session, user_ref: str, level: CourseLevel) -> None:
        """Enfriamiento por nivel (decisión D2): evita adivinar la clave con reintentos inmediatos."""
        limit = get_settings().LEVEL_ATTEMPTS_PER_HOUR
        if limit <= 0:
            return
        now = datetime.now(timezone.utc)
        recent = LevelsRepository.recent_attempt_times(db, user_ref, level.id, now - COOLDOWN_WINDOW)
        if len(recent) < limit:
            return
        retry_after = max(1, math.ceil((_aware(recent[-limit]) + COOLDOWN_WINDOW - now).total_seconds()))
        ATTEMPT_COOLDOWNS.inc()
        raise problem(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "attempt_cooldown",
            f"Ya usaste tus {limit} intentos de esta hora para este nivel. Repasa la lección y vuelve más tarde.",
            headers={"Retry-After": str(retry_after)},
        )

    @staticmethod
    async def award_points(
        user_ref: str,
        points: int,
        reason: str,
        *,
        source: PointsSourceLiteral,
        source_ref: str,
        idempotency_key: str,
    ) -> None:
        """Otorga puntos en gamification (best-effort): nunca bloquea la evaluación, pero registra cada fallo.

        La idempotency_key es determinista por evento: los reintentos y los envíos duplicados no otorgan dos veces.
        """
        settings = get_settings()
        if points == 0:
            return
        svc_token, api_key = await internal_auth(settings)
        if not svc_token and not api_key:
            logger.warning(
                "Puntos omitidos (%s): sin INTERNAL_API_KEYS ni cuenta de servicio KronIAM configurada",
                idempotency_key,
            )
            return
        award = PointsAwardContract(
            user_ref=user_ref,
            points=points,
            reason=reason[:255],
            source=source,
            source_ref=source_ref,
            idempotency_key=idempotency_key,
        )
        res = await http_client.post_json(
            gamification_url(settings.GAMIFICATION_URL, "award"),
            payload=award.model_dump(mode="json"),
            token=svc_token,
            api_key=api_key,
            default={},
            retries=2,
        )
        if not res.ok:
            logger.warning(
                "No se pudieron otorgar puntos (%s, status=%s, error=%s)", idempotency_key, res.status_code, res.error
            )

    @staticmethod
    async def issue_certificate(user: AuthUser, course: Course, evaluation_score: float) -> str | None:
        """Emite el certificado al completar un curso de blueprint, en nombre del estudiante."""
        return await issue_certificate(
            user.user_ref, user.username or user.email or user.user_ref, course, evaluation_score, token=user.raw_token
        )

    @staticmethod
    def certificate_policy(db: Session, course: Course, progress_map: dict) -> tuple[bool, float, str]:
        """Criterio objetivo (decisión D3): 10 lecciones de 10 preguntas, todas aprobadas y promedio mínimo."""
        settings = get_settings()
        levels = course.levels
        counts = LevelsRepository.question_counts(db, [lvl.id for lvl in levels])
        scores = [float(progress_map[lvl.id].score) for lvl in levels if lvl.id in progress_map]
        average = round(sum(scores) / len(scores), 2) if scores else 0.0
        if len(levels) < MIN_LESSONS_FOR_CERTIFICATE or min(
            (counts.get(lvl.id, 0) for lvl in levels), default=0
        ) < MIN_QUESTIONS_PER_LEVEL:
            return (
                False,
                average,
                f" Para obtener certificado se requieren al menos {MIN_LESSONS_FOR_CERTIFICATE} lecciones "
                f"de {MIN_QUESTIONS_PER_LEVEL} preguntas cada una.",
            )
        if average < settings.CERTIFICATE_MIN_AVERAGE:
            return (
                False,
                average,
                f" Tu promedio del curso es {average:.1f}% y el certificado requiere "
                f"{settings.CERTIFICATE_MIN_AVERAGE:.1f}%: mejora tus niveles con menor puntaje.",
            )
        return True, average, ""

    @classmethod
    async def evaluate_level(
        cls, db: Session, user: AuthUser, payload: EvaluateLevelIn, *, background: BackgroundTasks | None = None
    ) -> EvaluateLevelOut:
        """Corrige contra la clave guardada (nunca la del cliente) y decide puntos y certificado."""
        settings = get_settings()
        level = LevelsRepository.get_level_with_questions(db, payload.level_id)
        if not level:
            raise problem(status.HTTP_404_NOT_FOUND, "level_not_found", "Nivel no encontrado")
        prior_progress_map = ProgressService.ensure_level_accessible(db, user.user_ref, level)
        if not level.questions:
            raise problem(status.HTTP_400_BAD_REQUEST, "level_without_questions", "El nivel no tiene preguntas")

        submitted: dict[str, str] = {}
        for ans in payload.answers:
            if ans.question_id in submitted:
                raise problem(
                    status.HTTP_400_BAD_REQUEST,
                    "duplicate_answer",
                    "No se permiten respuestas duplicadas para la misma pregunta",
                )
            submitted[ans.question_id] = ans.selected_option.strip().upper()
        if set(submitted) - {q.id for q in level.questions}:
            raise problem(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "unknown_question",
                "Hay respuestas a preguntas que no pertenecen a este nivel",
            )
        cls.check_attempt_allowed(db, user.user_ref, level)

        results = [
            QuestionResultOut(
                question_id=q.id,
                correct=submitted.get(q.id) == q.correct_option.strip().upper(),
                explanation=q.explanation or "",
            )
            for q in level.questions
        ]
        score = round(sum(1 for r in results if r.correct) / len(level.questions) * 100.0, 2)
        passed = score >= level.passing_threshold
        was_already_passed = bool(prior_progress_map.get(level.id) and prior_progress_map[level.id].passed)
        blocked_reason = non_certifiable_reason(level.course)
        certifiable = blocked_reason is None
        feedback = (
            f"¡Nivel '{level.title}' superado con {score:.1f}%!"
            if passed
            else f"Obtuviste {score:.1f}% (requerido: {level.passing_threshold:.1f}%). Repasa y vuelve a intentarlo."
        )
        if blocked_reason:
            feedback += f" {blocked_reason}"

        LevelsRepository.add_attempt(db, user.user_ref, level.course_id, level.id, score, passed)
        LevelsRepository.upsert_level_progress(
            db=db,
            user_ref=user.user_ref,
            course_id=level.course_id,
            level_id=level.id,
            score=score,
            passed=passed,
            feedback=feedback,
        )
        LEVEL_ATTEMPTS.inc(result="passed" if passed else "failed")

        if certifiable and passed and not was_already_passed:
            await cls.award_points(
                user.user_ref,
                settings.POINTS_PER_LEVEL,
                f"Nivel completado: {level.title}",
                source="level_passed",
                source_ref=level.id,
                idempotency_key=f"level-pass:{level.id}",
            )

        progress_map = LevelsRepository.get_user_progress_map(db, user.user_ref)
        course_completed = all(
            bool(progress_map.get(lvl.id) and progress_map[lvl.id].passed) for lvl in level.course.levels
        )

        certificate_code: str | None = None
        certificate_review: str | None = None
        if course_completed and certifiable:
            eligible, average, note = cls.certificate_policy(db, level.course, progress_map)
            if not eligible:
                CERTIFICATES.inc(outcome="policy_unmet")
                feedback += note
            else:
                completion, is_new = LevelsRepository.get_or_create_course_completion(db, user.user_ref, level.course_id)
                if is_new:
                    await cls.award_points(
                        user.user_ref,
                        settings.POINTS_COURSE_BONUS,
                        f"Curso completado: {level.course.title}",
                        source="course_completed",
                        source_ref=level.course_id,
                        idempotency_key=f"course-complete:{level.course_id}",
                    )
                certificate_code = completion.certificate_code
                if not certificate_code and course_source(level.course) == SOURCE_CATALOG:
                    # Catálogo (D1): el instructor revisa antes de emitir; la revisión emite al aprobar.
                    review = await CertificateReviewService.request(db, user, level.course, average, background=background)
                    certificate_review = review.status
                    certificate_code = review.certificate_code
                    if review.status == "pending":
                        feedback += " Tu certificado quedó pendiente de la revisión del instructor del curso."
                elif not certificate_code:
                    certificate_code = await cls.issue_certificate(user, level.course, average)
                    if certificate_code:
                        LevelsRepository.get_or_create_course_completion(
                            db, user.user_ref, level.course_id, certificate_code=certificate_code
                        )
                    CERTIFICATES.inc(outcome="issued" if certificate_code else "issuer_failed")

        return EvaluateLevelOut(
            level_id=level.id,
            course_id=level.course_id,
            score=score,
            threshold=level.passing_threshold,
            passed=passed,
            course_completed=course_completed,
            feedback=feedback,
            certificate_code=certificate_code,
            certificate_review=certificate_review,
            certifiable=certifiable,
            question_results=results,
        )
