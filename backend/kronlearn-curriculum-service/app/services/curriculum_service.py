"""Motor de Motor Curricular (Diseño de Ruta Personalizada y Rúbricas Dinámicas)."""

import json
import logging

import httpx
from kronlearn_shared.contracts import (
    ActivitySpec,
    CourseBlueprint,
    EvaluationAndAdaptationSignal,
    LearnerProfile,
    LevelSpec,
    ModuleSpec,
    RubricCriterion,
    RubricLevel,
    RubricSpec,
)
from kronlearn_shared.observability import get_trace_id
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.curriculum_repo import CurriculumRepository
from app.schemas.curriculum import ApproveLevelRequest, ApproveLevelResponse

logger = logging.getLogger(__name__)


class CurriculumAIService:
    """Motor Curricular: transforma un LearnerProfile en un CourseBlueprint con rúbricas coherentes."""

    @staticmethod
    def _client():
        settings = get_settings()
        if not settings.OPENAI_API_KEY:
            return None
        from openai import AsyncOpenAI

        return AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    @staticmethod
    def _deterministic_blueprint(profile: LearnerProfile, trace_id: str | None) -> CourseBlueprint:
        topic = profile.target_topic
        pace_minutes = {"relaxed": 15, "moderate": 25, "intensive": 40}[profile.pace]
        primary_modality = profile.preferred_modalities[0] if profile.preferred_modalities else "practice"
        kind_map = {
            "reading": "lesson",
            "interactive": "practice",
            "quiz": "quiz",
            "case_study": "case_study",
            "project": "practice",
            "dialogue": "reflection",
        }
        act_kind = kind_map.get(primary_modality, "practice")

        rubric_1 = RubricSpec(
            title=f"Rúbrica de Fundamentos en {topic}",
            passing_threshold=70.0,
            evaluation_methodology="mixed",
            criteria=[
                RubricCriterion(
                    name="Comprensión de conceptos clave",
                    description=f"Domina el vocabulario y principios base de {topic}.",
                    weight=0.5,
                    levels=[
                        RubricLevel(label="Inicial", score=45.0, description="Identifica conceptos aislados"),
                        RubricLevel(label="Competente", score=75.0, description="Conecta conceptos correctamente"),
                        RubricLevel(label="Avanzado", score=95.0, description="Explica y sintetiza con precisión"),
                    ],
                ),
                RubricCriterion(
                    name="Aplicación contextual",
                    description=f"Resuelve un caso inicial de {topic}.",
                    weight=0.5,
                    levels=[
                        RubricLevel(label="Inicial", score=45.0, description="Solución incompleta"),
                        RubricLevel(label="Competente", score=75.0, description="Solución funcional"),
                        RubricLevel(label="Avanzado", score=95.0, description="Solución óptima y justificada"),
                    ],
                ),
            ],
        )

        rubric_2 = RubricSpec(
            title=f"Rúbrica de Dominio Aplicado en {topic}",
            passing_threshold=75.0,
            evaluation_methodology="project_review",
            criteria=[
                RubricCriterion(
                    name="Ejecución práctica",
                    description=f"Implementa una solución real relacionada con {profile.learning_goals[0]}.",
                    weight=0.6,
                    levels=[
                        RubricLevel(label="Inicial", score=45.0, description="Implementación parcial"),
                        RubricLevel(label="Avanzado", score=95.0, description="Implementación completa"),
                    ],
                ),
                RubricCriterion(
                    name="Criterio y reflexión",
                    description="Evalúa trade-offs y justifica decisiones.",
                    weight=0.4,
                    levels=[
                        RubricLevel(label="Inicial", score=45.0, description="Sin justificación"),
                        RubricLevel(label="Avanzado", score=95.0, description="Análisis riguroso"),
                    ],
                ),
            ],
        )

        return CourseBlueprint(
            trace_id=trace_id,
            user_ref=profile.user_ref,
            topic=topic,
            title=f"Ruta Personalizada: {topic}",
            description=(
                f"Curso diseñado para nivel {profile.prior_knowledge_level} con ritmo {profile.pace}, "
                f"enfocado en {', '.join(profile.learning_goals[:2])}."
            ),
            target_profile_id=profile.profile_id,
            learning_outcomes=profile.learning_goals,
            modules=[
                ModuleSpec(
                    order=1,
                    title=f"Fundamentos de {topic}",
                    description=f"Bases conceptuales adaptadas a tu perfil ({profile.cognitive_profile.learning_style}).",
                    levels=[
                        LevelSpec(
                            order=1,
                            title=f"Introducción guiada a {topic}",
                            learning_objectives=[f"Comprender los pilares de {topic}"],
                            activities=[
                                ActivitySpec(
                                    title=f"Exploración práctica: {topic}",
                                    kind=act_kind,
                                    instructions=f"Completa la guía inicial sobre {topic} y responde el reto aplicado.",
                                    estimated_minutes=pace_minutes,
                                    rubric_id=rubric_1.rubric_id,
                                )
                            ],
                            rubric=rubric_1,
                        )
                    ],
                ),
                ModuleSpec(
                    order=2,
                    title=f"Aplicación Práctica en {topic}",
                    description=f"Proyecto guiado orientado a {profile.learning_goals[0]}.",
                    levels=[
                        LevelSpec(
                            order=1,
                            title=f"Desafío integrador de {topic}",
                            learning_objectives=profile.learning_goals,
                            activities=[
                                ActivitySpec(
                                    title=f"Proyecto aplicado: {profile.learning_goals[0]}",
                                    kind="case_study",
                                    instructions="Desarrolla y documenta tu propuesta aplicando los criterios de la rúbrica.",
                                    estimated_minutes=pace_minutes + 10,
                                    rubric_id=rubric_2.rubric_id,
                                )
                            ],
                            rubric=rubric_2,
                        )
                    ],
                ),
            ],
            glossary_terms={
                topic: f"Área de estudio principal de esta ruta personalizada ({profile.prior_knowledge_level})."
            },
        )

    @classmethod
    async def design_course(cls, db: Session, profile: LearnerProfile) -> CourseBlueprint:
        settings = get_settings()
        trace_id = get_trace_id() or profile.trace_id
        client = cls._client()
        blueprint: CourseBlueprint | None = None

        if client is not None:
            try:
                resp = await client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    temperature=settings.OPENAI_TEMPERATURE,
                    max_tokens=settings.OPENAI_MAX_TOKENS,
                    response_format={"type": "json_object"},
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Eres CURRICULUM, diseñador instruccional experto en aprendizaje adaptativo universal. "
                                "Dado un LearnerProfile, diseña un CourseBlueprint JSON completo y agnóstico a la temática, "
                                "con módulos, niveles, actividades y rúbricas cuyos pesos sumen 1.0."
                            ),
                        },
                        {"role": "user", "content": profile.model_dump_json()},
                    ],
                )
                raw = json.loads(resp.choices[0].message.content or "{}")
                raw["user_ref"] = profile.user_ref
                raw["target_profile_id"] = profile.profile_id
                raw["trace_id"] = trace_id
                blueprint = CourseBlueprint(**raw)
            except Exception as exc:
                logger.warning("Fallo LLM diseñando curso, usando respaldo determinista: %s", exc)

        if blueprint is None:
            blueprint = cls._deterministic_blueprint(profile, trace_id)

        CurriculumRepository.save_blueprint(
            db=db,
            user_ref=blueprint.user_ref,
            profile_id=blueprint.target_profile_id,
            topic=blueprint.topic,
            title=blueprint.title,
            payload=blueprint.model_dump(mode="json"),
        )
        return blueprint

    @classmethod
    async def recalibrate_course(
        cls, db: Session, profile: LearnerProfile, signal: EvaluationAndAdaptationSignal
    ) -> CourseBlueprint:
        """Recalibra dinámicamente la ruta de aprendizaje a partir de una señal de Motor de Evaluación."""
        actions = {a.action for a in signal.adaptations}
        if "remedial_content" in actions and signal.knowledge_gaps:
            profile.learning_goals = list(dict.fromkeys(signal.knowledge_gaps + profile.learning_goals))
            profile.pace = "relaxed"
        elif "accelerate" in actions:
            next_level = {"none": "beginner", "beginner": "intermediate", "intermediate": "advanced", "advanced": "advanced"}
            profile.prior_knowledge_level = next_level[profile.prior_knowledge_level]  # type: ignore[assignment]
            profile.pace = "intensive"

        blueprint = await cls.design_course(db, profile)
        blueprint.title = f"Ruta Recalibrada: {profile.target_topic}"
        return blueprint

    @classmethod
    async def review_level(cls, db: Session, level_id: str, req: ApproveLevelRequest) -> ApproveLevelResponse:
        settings = get_settings()
        ai_summary = f"Revisión pedagógica completada para '{req.title}' ({req.decision})."
        suggestions = ["Mantener alineación entre objetivos, actividades y rúbrica."]
        triggered = False

        if req.decision == "approved" and settings.LEVELS_URL:
            headers = {}
            if settings.IA_CURRICULUM_TOKEN:
                headers["x-api-key"] = settings.IA_CURRICULUM_TOKEN
            trace_id = get_trace_id()
            if trace_id:
                headers["X-Trace-ID"] = trace_id
            try:
                async with httpx.AsyncClient(timeout=6.0) as client:
                    r = await client.post(
                        f"{settings.LEVELS_URL}/api/v1/levels/{req.user_ref}/generate-next",
                        headers=headers,
                    )
                    triggered = r.status_code in (200, 201)
            except Exception as exc:
                logger.warning("No se pudo notificar siguiente nivel a LEVELS: %s", exc)

        CurriculumRepository.save_review(
            db=db,
            level_id=level_id,
            user_ref=req.user_ref,
            decision=req.decision,
            reviewer_note=req.reviewer_note,
            ai_feedback={"summary": ai_summary, "suggestions": suggestions},
        )
        return ApproveLevelResponse(
            level_id=level_id,
            decision=req.decision,
            next_level_triggered=triggered,
            ai_summary=ai_summary,
            suggestions=suggestions,
        )
