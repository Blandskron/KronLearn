"""Motor de Motor Curricular (Diseño de Ruta Personalizada y Rúbricas Dinámicas)."""

import logging
from urllib.parse import quote

from kronlearn_shared.ai import LLMGateway, get_llm_gateway
from kronlearn_shared.contracts import (
    ActivitySpec,
    CourseBlueprint,
    EvaluationAndAdaptationSignal,
    LearnerProfile,
    LevelApprovalContract,
    LevelSpec,
    ModuleSpec,
    RubricCriterion,
    RubricLevel,
    RubricSpec,
    learning_paths_url,
)
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.observability import get_trace_id
from kronlearn_shared.orchestration import MIN_LESSONS_FOR_CERTIFICATE, validate_pedagogical_coherence
from kronlearn_shared.security import aresolve_internal_auth
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.repositories.curriculum_repo import CurriculumRepository
from app.schemas.curriculum import ApproveLevelRequest, ApproveLevelResponse

logger = logging.getLogger(__name__)


class PedagogicalReviewFeedback(BaseModel):
    summary: str = Field(..., min_length=1)
    suggestions: list[str] = Field(default_factory=list, min_length=1)


class CurriculumAIService:
    """Diseñador Curricular Adaptativo: transforma LearnerProfile en CourseBlueprint con rúbricas."""

    MIN_LESSONS_PER_COURSE = MIN_LESSONS_FOR_CERTIFICATE
    _http_client: InternalServiceClient | None = None

    @classmethod
    def _get_http_client(cls) -> InternalServiceClient:
        if cls._http_client is None:
            cls._http_client = InternalServiceClient(timeout_seconds=6.0)
        return cls._http_client

    @classmethod
    async def aclose_http_client(cls) -> None:
        if cls._http_client is not None:
            await cls._http_client.aclose()
            cls._http_client = None

    @staticmethod
    def _gateway(external_allowed: bool = True) -> LLMGateway:
        settings = get_settings()
        return get_llm_gateway(
            privacy_mode=None if external_allowed else "strict-local",
            primary_provider=settings.LLM_PROVIDER or None,
            primary_model=settings.LLM_MODEL or None,
            primary_base_url=settings.LLM_BASE_URL or None,
            primary_api_key=settings.LLM_API_KEY or None,
            fallback_chain=settings.LLM_FALLBACK_CHAIN or None,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )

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
        cls,
        db: Session,
        profile: LearnerProfile,
        title_override: str | None = None,
        *,
        external_allowed: bool = True,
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
        blueprint = await cls._gateway(external_allowed).generate_structured(
            schema=CourseBlueprint,
            messages=messages,
            fallback_fn=lambda: cls._deterministic_blueprint(profile, trace_id),
            capability="curriculum_design",
            user_ref=profile.user_ref,
        )
        blueprint.user_ref = profile.user_ref
        blueprint.target_profile_id = profile.profile_id
        blueprint.topic = profile.target_topic
        blueprint.trace_id = trace_id
        blueprint = cls._ensure_min_lessons(blueprint, profile, trace_id)

        coherence_issues = validate_pedagogical_coherence(blueprint)
        if coherence_issues:
            logger.warning(
                "CourseBlueprint no superó validate_pedagogical_coherence (%s); usando fallback determinista.",
                "; ".join(coherence_issues),
            )
            blueprint = cls._deterministic_blueprint(profile, trace_id)

        if title_override:
            blueprint.title = title_override
        await run_in_threadpool(
            CurriculumRepository.save_blueprint,
            db=db,
            user_ref=blueprint.user_ref,
            profile_id=blueprint.target_profile_id,
            topic=blueprint.topic,
            title=blueprint.title,
            payload=blueprint.model_dump(mode="json"),
            course_id=blueprint.course_id,
        )
        return blueprint

    @classmethod
    async def recalibrate_course(
        cls,
        db: Session,
        profile: LearnerProfile,
        signal: EvaluationAndAdaptationSignal,
        *,
        external_allowed: bool = True,
    ) -> CourseBlueprint:
        """Recalibra dinámicamente la ruta de aprendizaje a partir de una señal de Motor de Evaluación."""
        updated_profile = profile.model_copy(deep=True)
        actions = {a.action for a in signal.adaptations}
        remedial_applied = False
        if "remedial_content" in actions and signal.knowledge_gaps:
            updated_profile.learning_goals = list(dict.fromkeys(signal.knowledge_gaps + updated_profile.learning_goals))
            updated_profile.pace = "relaxed"
            remedial_applied = True
        if "change_modality" in actions and "interactive" not in updated_profile.preferred_modalities:
            updated_profile.preferred_modalities = ["interactive", *updated_profile.preferred_modalities]
        if "adjust_pace" in actions and not remedial_applied and updated_profile.pace == "intensive":
            updated_profile.pace = "moderate"
        if "accelerate" in actions and not remedial_applied:
            next_level = {"none": "beginner", "beginner": "intermediate", "intermediate": "advanced", "advanced": "advanced"}
            updated_profile.prior_knowledge_level = next_level[updated_profile.prior_knowledge_level]  # type: ignore[assignment]
            updated_profile.pace = "intensive"

        return await cls.design_course(
            db,
            updated_profile,
            title_override=f"Ruta Recalibrada: {updated_profile.target_topic}",
            external_allowed=external_allowed,
        )

    @classmethod
    async def review_level(
        cls, db: Session, level_id: str, req: ApproveLevelRequest, reviewer_ref: str | None = None
    ) -> ApproveLevelResponse:
        settings = get_settings()
        fallback_feedback = PedagogicalReviewFeedback(
            summary=f"Revisión pedagógica completada para '{req.title}' ({req.decision}).",
            suggestions=[
                "Mantener alineación entre objetivos, actividades y rúbrica.",
                "Verificar progresión gradual de dificultad en el siguiente nivel.",
            ],
        )
        feedback = await cls._gateway().generate_structured(
            schema=PedagogicalReviewFeedback,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Eres un revisor pedagógico de KronLearn. Genera un resumen breve y 2 sugerencias "
                        "accionables en JSON (`summary`, `suggestions`) para el dictamen de un nivel."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Nivel: {req.title}\nDescripción: {req.description}\n"
                        f"Decisión: {req.decision}\nNota del revisor: {req.reviewer_note or 'Sin nota'}"
                    ),
                },
            ],
            fallback_fn=lambda: fallback_feedback,
            capability="pedagogical_review",
            user_ref=req.user_ref,
        )
        ai_summary = feedback.summary
        suggestions = feedback.suggestions
        triggered = False

        if req.decision == "approved" and settings.LEVELS_URL:
            # learning-paths solo acepta la identidad `curriculum` (cuenta de servicio KronIAM o clave interna).
            svc_token, api_key = await aresolve_internal_auth(settings.INTERNAL_API_KEYS, "curriculum")
            approval = LevelApprovalContract(user_ref=req.user_ref, reviewer_ref=reviewer_ref, note=req.reviewer_note)
            result = await cls._get_http_client().post_json(
                learning_paths_url(settings.LEVELS_URL, "approve_level", level_id=quote(level_id, safe="")),
                payload=approval.model_dump(mode="json"),
                token=svc_token,
                api_key=api_key,
                default={},
            )
            triggered = result.ok
            if not result.ok:
                logger.warning(
                    "No se pudo notificar siguiente nivel a LEVELS (status=%s, error=%s)",
                    result.status_code,
                    result.error,
                )

        await run_in_threadpool(
            CurriculumRepository.save_review,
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
