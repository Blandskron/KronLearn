"""Motor de Motor Curricular (Diseño de Ruta Personalizada y Rúbricas Dinámicas)."""

import logging

import httpx
from kronlearn_shared.ai import AIRoutingConfig, LLMGateway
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
    """Diseñador Curricular Adaptativo: transforma LearnerProfile en CourseBlueprint con rúbricas."""

    MIN_LESSONS_PER_COURSE = 10

    @staticmethod
    def _gateway() -> LLMGateway:
        settings = get_settings()
        routing = AIRoutingConfig.from_env(
            primary_provider=settings.LLM_PROVIDER or None,
            primary_model=settings.LLM_MODEL or None,
            primary_base_url=settings.LLM_BASE_URL or None,
            primary_api_key=settings.LLM_API_KEY or None,
            fallback_chain=settings.LLM_FALLBACK_CHAIN or None,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
        return LLMGateway(routing=routing)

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

        def _make_lesson_rubric(lesson_num: int, lesson_title: str, threshold: float) -> RubricSpec:
            return RubricSpec(
                title=f"Rúbrica Lección {lesson_num}: {lesson_title}",
                passing_threshold=threshold,
                evaluation_methodology="mixed" if lesson_num <= 5 else "project_review",
                criteria=[
                    RubricCriterion(
                        name="Comprensión de conceptos clave",
                        description=f"Domina los principios abordados en '{lesson_title}' sobre {topic}.",
                        weight=0.5,
                        levels=[
                            RubricLevel(label="Inicial", score=45.0, description="Identifica conceptos aislados"),
                            RubricLevel(label="Competente", score=75.0, description="Conecta conceptos correctamente"),
                            RubricLevel(label="Avanzado", score=95.0, description="Explica y sintetiza con precisión"),
                        ],
                    ),
                    RubricCriterion(
                        name="Aplicación contextual",
                        description=f"Resuelve ejercicios y casos prácticos de '{lesson_title}' en {topic}.",
                        weight=0.5,
                        levels=[
                            RubricLevel(label="Inicial", score=45.0, description="Solución incompleta"),
                            RubricLevel(label="Competente", score=75.0, description="Solución funcional"),
                            RubricLevel(label="Avanzado", score=95.0, description="Solución óptima y justificada"),
                        ],
                    ),
                ],
            )

        primary_goal = profile.learning_goals[0] if profile.learning_goals else f"Dominar {topic}"
        learning_goals = profile.learning_goals or [primary_goal]

        mod1_templates = [
            (f"Introducción guiada a {topic}", f"Comprender los pilares fundamentales de {topic}"),
            (f"Conceptos y terminología clave de {topic}", f"Distinguir la terminología esencial de {topic}"),
            (f"Principios operativos de {topic}", f"Aplicar los principios operativos básicos de {topic}"),
            (f"Análisis de casos base en {topic}", f"Interpretar escenarios iniciales reales de {topic}"),
            (f"Práctica estructurada de fundamentos en {topic}", f"Resolver ejercicios guiados de fundamentos en {topic}"),
        ]
        mod2_templates = [
            (f"Resolución de problemas intermedios en {topic}", f"Abordar problemas de complejidad media en {topic}"),
            (f"Herramientas y buenas prácticas en {topic}", f"Seleccionar buenas prácticas y herramientas para {topic}"),
            (f"Diagnóstico y corrección de errores en {topic}", f"Detectar y corregir fallos comunes en {topic}"),
            (f"Optimización y criterios de calidad en {topic}", f"Evaluar soluciones con criterios de calidad en {topic}"),
            (f"Desafío integrador de {topic}", f"Integrar los conocimientos de {topic} orientados a {primary_goal}"),
        ]

        mod1_levels: list[LevelSpec] = []
        for idx, (lvl_title, lvl_obj) in enumerate(mod1_templates, start=1):
            rubric = _make_lesson_rubric(idx, lvl_title, 70.0)
            mod1_levels.append(
                LevelSpec(
                    order=idx,
                    title=lvl_title,
                    learning_objectives=[lvl_obj, primary_goal],
                    activities=[
                        ActivitySpec(
                            title=f"Lección {idx}: {lvl_title}",
                            kind=act_kind,
                            instructions=f"Completa la lección '{lvl_title}' y aprueba la evaluación de 10 preguntas.",
                            estimated_minutes=pace_minutes,
                            rubric_id=rubric.rubric_id,
                        )
                    ],
                    rubric=rubric,
                )
            )

        mod2_levels: list[LevelSpec] = []
        for idx, (lvl_title, lvl_obj) in enumerate(mod2_templates, start=1):
            lesson_num = idx + len(mod1_templates)
            rubric = _make_lesson_rubric(lesson_num, lvl_title, 75.0)
            mod2_levels.append(
                LevelSpec(
                    order=idx,
                    title=lvl_title,
                    learning_objectives=[lvl_obj, *learning_goals[:2]],
                    activities=[
                        ActivitySpec(
                            title=f"Lección {lesson_num}: {lvl_title}",
                            kind="case_study",
                            instructions=f"Desarrolla el reto práctico '{lvl_title}' y aprueba las 10 preguntas con rúbrica.",
                            estimated_minutes=pace_minutes + 5,
                            rubric_id=rubric.rubric_id,
                        )
                    ],
                    rubric=rubric,
                )
            )

        return CourseBlueprint(
            trace_id=trace_id,
            user_ref=profile.user_ref,
            topic=topic,
            title=f"Ruta Personalizada: {topic}",
            description=(
                f"Curso de 10 lecciones diseñado para nivel {profile.prior_knowledge_level} con ritmo {profile.pace}, "
                f"enfocado en {', '.join(learning_goals[:2])}."
            ),
            target_profile_id=profile.profile_id,
            learning_outcomes=learning_goals,
            modules=[
                ModuleSpec(
                    order=1,
                    title=f"Fundamentos de {topic}",
                    description=f"Bases conceptuales adaptadas a tu perfil ({profile.cognitive_profile.learning_style}).",
                    levels=mod1_levels,
                ),
                ModuleSpec(
                    order=2,
                    title=f"Aplicación Práctica en {topic}",
                    description=f"Dominio aplicado orientado a {primary_goal}.",
                    levels=mod2_levels,
                ),
            ],
            glossary_terms={
                f"Fundamentos de {topic}": f"Principios y conceptos estructurales que sustentan la práctica en {topic}.",
                f"Modelo operativo en {topic}": f"Marco metodológico para descomponer y resolver problemas en {topic}.",
                f"Caso práctico de {topic}": f"Escenario real o simulado donde se aplican criterios técnicos de {topic}.",
                f"Diagnóstico en {topic}": f"Identificación sistemática de causas raíz y oportunidades de mejora en {topic}.",
                f"Criterio de calidad en {topic}": f"Estándar verificable para evaluar precisión, claridad y eficacia en {topic}.",
                f"Transferencia aplicada en {topic}": f"Capacidad de adaptar lo aprendido en {topic} a contextos nuevos e inéditos.",
            },
        )

    @classmethod
    def _ensure_min_lessons(
        cls, blueprint: CourseBlueprint, profile: LearnerProfile, trace_id: str | None
    ) -> CourseBlueprint:
        """Garantiza que todo CourseBlueprint tenga al menos 10 lecciones (niveles) para certificación."""
        total_levels = sum(len(m.levels) for m in blueprint.modules)
        if total_levels >= cls.MIN_LESSONS_PER_COURSE:
            return blueprint

        fallback = cls._deterministic_blueprint(profile, trace_id)
        fallback_levels = [lvl for mod in fallback.modules for lvl in mod.levels]
        existing_titles = {lvl.title.strip().lower() for mod in blueprint.modules for lvl in mod.levels}

        if not blueprint.modules:
            return fallback

        target_mod = blueprint.modules[-1]
        next_order = max((lvl.order for lvl in target_mod.levels), default=0) + 1
        for cand in fallback_levels:
            if total_levels >= cls.MIN_LESSONS_PER_COURSE:
                break
            if cand.title.strip().lower() in existing_titles:
                continue
            cloned = cand.model_copy(deep=True)
            cloned.order = next_order
            target_mod.levels.append(cloned)
            existing_titles.add(cloned.title.strip().lower())
            next_order += 1
            total_levels += 1
        return blueprint

    @classmethod
    async def design_course(
        cls, db: Session, profile: LearnerProfile, title_override: str | None = None
    ) -> CourseBlueprint:
        trace_id = get_trace_id() or profile.trace_id
        messages = [
            {
                "role": "system",
                "content": (
                    "Eres el diseñador instruccional de KronLearn para aprendizaje adaptativo universal. "
                    "Dado un LearnerProfile, diseña un CourseBlueprint JSON completo y agnóstico a la temática, "
                    "con módulos, niveles, actividades y rúbricas cuyos pesos sumen 1.0."
                ),
            },
            {"role": "user", "content": profile.model_dump_json()},
        ]
        blueprint = await cls._gateway().generate_structured(
            schema=CourseBlueprint,
            messages=messages,
            fallback_fn=lambda: cls._deterministic_blueprint(profile, trace_id),
            capability="curriculum_design",
            user_ref=profile.user_ref,
        )
        blueprint.user_ref = profile.user_ref
        blueprint.target_profile_id = profile.profile_id
        blueprint.trace_id = trace_id
        blueprint = cls._ensure_min_lessons(blueprint, profile, trace_id)

        if title_override:
            blueprint.title = title_override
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
        updated_profile = profile.model_copy(deep=True)
        actions = {a.action for a in signal.adaptations}
        if "remedial_content" in actions and signal.knowledge_gaps:
            updated_profile.learning_goals = list(dict.fromkeys(signal.knowledge_gaps + updated_profile.learning_goals))
            updated_profile.pace = "relaxed"
        if "accelerate" in actions:
            next_level = {"none": "beginner", "beginner": "intermediate", "intermediate": "advanced", "advanced": "advanced"}
            updated_profile.prior_knowledge_level = next_level[updated_profile.prior_knowledge_level]  # type: ignore[assignment]
            updated_profile.pace = "intensive"

        return await cls.design_course(
            db,
            updated_profile,
            title_override=f"Ruta Recalibrada: {updated_profile.target_topic}",
        )

    @classmethod
    async def review_level(cls, db: Session, level_id: str, req: ApproveLevelRequest) -> ApproveLevelResponse:
        settings = get_settings()
        ai_summary = f"Revisión pedagógica completada para '{req.title}' ({req.decision})."
        suggestions = ["Mantener alineación entre objetivos, actividades y rúbrica."]
        triggered = False

        if req.decision == "approved" and settings.LEVELS_URL:
            headers = {}
            internal_keys = [k.strip() for k in settings.INTERNAL_API_KEYS.split(",") if k.strip()]
            api_key = internal_keys[0] if internal_keys else settings.IA_CURRICULUM_TOKEN
            if api_key:
                headers["X-API-KEY"] = api_key
            trace_id = get_trace_id()
            if trace_id:
                headers["X-Trace-ID"] = trace_id
            try:
                from urllib.parse import quote

                safe_ref = quote(req.user_ref, safe="")
                async with httpx.AsyncClient(timeout=6.0) as client:
                    r = await client.post(
                        f"{settings.LEVELS_URL}/api/v1/levels/{safe_ref}/generate-next",
                        headers=headers,
                    )
                    triggered = r.status_code in (200, 201, 202)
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
