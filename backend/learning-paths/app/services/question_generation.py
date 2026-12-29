"""Preguntas de cada nivel escritas por evaluation al materializar un curso (Ciclo 3, decisión D4).

- Una petición por nivel a ``POST /api/v1/evaluation/internal/questions/generate`` con la identidad ``levels:``.
  No viaja ningún dato del estudiante: solo tema, título y objetivos del nivel.
- Concurrencia limitada y un presupuesto total de tiempo: lo que no llega a tiempo, o no cumple el contrato,
  se completa con el banco de plantillas. Nunca se inventan preguntas fuera de esas dos fuentes.
- Cada nivel queda marcado ``llm``, ``mixed`` o ``template``; el curso entero de plantillas no certifica.
"""

import asyncio
import logging

from kronlearn_shared.contracts import (
    MIN_QUESTIONS_PER_LEVEL,
    GeneratedQuestionContract,
    QuestionGenerationRequestContract,
    QuestionGenerationResultContract,
    evaluation_url,
)
from kronlearn_shared.http import InternalServiceClient
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import LEVEL_QUESTIONS, QUESTION_REGENERATIONS
from app.models.level import Course, LevelAttempt, LevelQuestion, UserLevelProgress
from app.schemas.level import LevelSeedIn, QuestionSeedIn
from app.services.common import (
    QUESTIONS_LLM,
    QUESTIONS_MIXED,
    QUESTIONS_TEMPLATE,
    SOURCE_BLUEPRINT,
    course_source,
    internal_auth,
    is_certifiable,
    question_source,
)
from app.services.question_bank import shuffle_question

logger = logging.getLogger(__name__)

_LETTERS = ("A", "B", "C", "D")

# Cliente propio: escribir preguntas tarda mucho más que las demás llamadas internas (8 s).
generation_client = InternalServiceClient(timeout_seconds=get_settings().QUESTION_GENERATION_TIMEOUT_SECONDS)


def seed_from_generated(question: GeneratedQuestionContract) -> QuestionSeedIn | None:
    """Pregunta del modelo con letras A–D y opciones barajadas; None si no tiene exactamente 4 opciones."""
    if len(question.options) != len(_LETTERS):
        return None
    try:
        seed = QuestionSeedIn(
            prompt=question.question.strip(),
            options=dict(zip(_LETTERS, question.options, strict=True)),
            correct_option=_LETTERS[question.correct_index],
            explanation=question.explanation.strip(),
        )
    except ValidationError:
        return None
    return shuffle_question(seed)


def merge_questions(generated: list[QuestionSeedIn], templates: list[QuestionSeedIn]) -> tuple[list[QuestionSeedIn], str]:
    """Hasta MIN_QUESTIONS_PER_LEVEL preguntas: primero las generadas, después plantillas sin repetir enunciado."""
    chosen: list[QuestionSeedIn] = []
    seen: set[str] = set()
    for question in generated:
        key = question.prompt.strip().lower()
        if key not in seen and len(chosen) < MIN_QUESTIONS_PER_LEVEL:
            seen.add(key)
            chosen.append(question)
    own = len(chosen)
    for question in templates:
        key = question.prompt.strip().lower()
        if len(chosen) >= MIN_QUESTIONS_PER_LEVEL:
            break
        if key not in seen:
            seen.add(key)
            chosen.append(question)
    if own >= MIN_QUESTIONS_PER_LEVEL:
        return chosen, QUESTIONS_LLM
    return chosen, QUESTIONS_MIXED if own else QUESTIONS_TEMPLATE


def course_question_source(level_sources: dict[str, str]) -> str:
    values = set(level_sources.values())
    if values == {QUESTIONS_LLM}:
        return QUESTIONS_LLM
    if values <= {QUESTIONS_TEMPLATE}:
        return QUESTIONS_TEMPLATE
    return QUESTIONS_MIXED


class QuestionGenerator:
    @staticmethod
    async def _generate(topic: str, level: LevelSeedIn, gate: asyncio.Semaphore) -> list[QuestionSeedIn]:
        objectives = [o.strip()[:500] for o in level.learning_objectives if o and o.strip()][:12] or [level.title]
        request = QuestionGenerationRequestContract(
            topic=topic.strip()[:255] or level.title[:255],
            level_title=level.title.strip()[:255],
            learning_objectives=objectives,
            question_count=MIN_QUESTIONS_PER_LEVEL,
        )
        settings = get_settings()
        svc_token, api_key = await internal_auth(settings)
        async with gate:
            res = await generation_client.post_json(
                evaluation_url(settings.EVALUATION_URL, "generate_questions"),
                request.model_dump(),
                token=svc_token,
                api_key=api_key,
                default={},
            )
        if not res.ok:
            logger.warning("evaluation no generó preguntas (status=%s, error=%s)", res.status_code, res.error)
            return []
        try:
            result = QuestionGenerationResultContract.model_validate(res.data)
        except ValidationError as exc:
            logger.warning("evaluation devolvió preguntas fuera de contrato: %s errores", exc.error_count())
            return []
        if result.source != QUESTIONS_LLM:
            return []
        return [seed for seed in (seed_from_generated(q) for q in result.questions) if seed is not None]

    @classmethod
    async def fill_levels(cls, topic: str, levels: list[LevelSeedIn]) -> tuple[list[LevelSeedIn], dict[str, str]]:
        """Sustituye las plantillas de cada nivel por preguntas generadas cuando las hay.

        Devuelve los niveles y el origen por ``order_index`` (en texto, para guardarlo en JSON).
        """
        settings = get_settings()
        generated: dict[int, list[QuestionSeedIn]] = {}
        if settings.QUESTION_GENERATION_ENABLED and levels:
            gate = asyncio.Semaphore(max(1, settings.QUESTION_GENERATION_CONCURRENCY))
            tasks = {asyncio.create_task(cls._generate(topic, lvl, gate)): lvl.order_index for lvl in levels}
            done, pending = await asyncio.wait(tasks, timeout=settings.QUESTION_GENERATION_BUDGET_SECONDS)
            for task in pending:
                task.cancel()
            if pending:
                await asyncio.gather(*pending, return_exceptions=True)
                logger.warning("%s niveles sin preguntas generadas a tiempo; se usan plantillas", len(pending))
            for task in done:
                if task.exception() is not None:
                    logger.warning("Fallo al generar preguntas de un nivel: %r", task.exception())
                    continue
                generated[tasks[task]] = task.result()

        filled: list[LevelSeedIn] = []
        sources: dict[str, str] = {}
        for lvl in levels:
            questions, source = merge_questions(generated.get(lvl.order_index, []), lvl.questions)
            filled.append(lvl.model_copy(update={"questions": questions}))
            sources[str(lvl.order_index)] = source
            LEVEL_QUESTIONS.inc(source=source)
        return filled, sources


class QuestionRegenerator:
    """Vuelve a pedir a evaluation las preguntas de los niveles que quedaron con plantillas.

    Solo toca niveles que nadie rindió ni aprobó: un intento o una aprobación ya registrados se corrigieron con
    esas preguntas y no se reescriben. Al terminar se recalcula el origen del curso; si deja de ser solo de
    plantillas, vuelve a ser certificable (D4). Idempotente: un nivel ya ``llm`` no se vuelve a pedir.
    """

    @staticmethod
    def _touched_levels(db: Session, course: Course) -> set[str]:
        ids = [lvl.id for lvl in course.levels]
        attempted = db.scalars(select(LevelAttempt.level_id).where(LevelAttempt.level_id.in_(ids)))
        progressed = db.scalars(select(UserLevelProgress.level_id).where(UserLevelProgress.level_id.in_(ids)))
        return set(attempted) | set(progressed)

    @classmethod
    async def regenerate_course(cls, db: Session, course: Course) -> dict[str, int]:
        """No hace commit. Devuelve conteos de niveles regenerados, conservados y aún de plantillas."""
        meta = dict(course.generation_metadata or {})
        sources: dict[str, str] = dict(meta.get("question_sources") or {})
        touched = cls._touched_levels(db, course)
        pending = [lvl for lvl in course.levels if sources.get(str(lvl.order_index)) != QUESTIONS_LLM]
        kept = [lvl for lvl in pending if lvl.id in touched]
        candidates = [lvl for lvl in pending if lvl.id not in touched]
        regenerated = 0
        if candidates:
            seeds = [
                LevelSeedIn(
                    order_index=lvl.order_index,
                    title=lvl.title,
                    learning_objectives=list(lvl.learning_objectives or []),
                    passing_threshold=lvl.passing_threshold,
                    questions=[
                        QuestionSeedIn(
                            prompt=q.prompt, options=q.options, correct_option=q.correct_option, explanation=q.explanation
                        )
                        for q in lvl.questions
                    ],
                )
                for lvl in candidates
            ]
            filled, new_sources = await QuestionGenerator.fill_levels(course.topic, seeds)
            for lvl, seed in zip(candidates, filled, strict=True):
                source = new_sources[str(lvl.order_index)]
                if source == QUESTIONS_TEMPLATE:
                    continue  # evaluation sigue sin modelo: el nivel queda como estaba
                lvl.questions.clear()
                lvl.questions.extend(
                    LevelQuestion(prompt=q.prompt, options=q.options, correct_option=q.correct_option, explanation=q.explanation)
                    for q in seed.questions
                )
                sources[str(lvl.order_index)] = source
                regenerated += 1
                QUESTION_REGENERATIONS.inc(outcome=source)
        for lvl in course.levels:
            sources.setdefault(str(lvl.order_index), QUESTIONS_TEMPLATE)
        meta["question_sources"] = sources
        meta["question_source"] = course_question_source(sources)
        course.generation_metadata = meta  # reasignar: SQLAlchemy no detecta cambios dentro del JSON
        still = sum(1 for lvl in course.levels if sources[str(lvl.order_index)] == QUESTIONS_TEMPLATE)
        return {"levels_regenerated": regenerated, "levels_kept_attempted": len(kept), "levels_still_template": still}

    @classmethod
    async def regenerate_pending(cls, db: Session, limit: int = 20) -> dict[str, int]:
        """Cursos de blueprint con preguntas ``template`` o ``mixed``, los más antiguos primero. Hace commit por curso."""
        totals = {"courses": 0, "levels_regenerated": 0, "levels_kept_attempted": 0, "levels_still_template": 0,
                  "courses_now_certifiable": 0}
        candidates = [
            c
            for c in db.scalars(select(Course).where(Course.is_catalog_seed.is_(False)).order_by(Course.created_at))
            if course_source(c) == SOURCE_BLUEPRINT and question_source(c) in (QUESTIONS_TEMPLATE, QUESTIONS_MIXED)
        ]
        for course in candidates[: max(1, limit)]:
            was_certifiable = is_certifiable(course)
            result = await cls.regenerate_course(db, course)
            db.commit()
            totals["courses"] += 1
            for key, value in result.items():
                totals[key] += value
            if not was_certifiable and is_certifiable(course):
                totals["courses_now_certifiable"] += 1
        logger.info("Regeneración de preguntas: %s", totals)
        return totals
