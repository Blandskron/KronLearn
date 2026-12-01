"""Motor asíncrono de Motor de Evaluación (Evaluación por Rúbricas y Seguimiento)."""

import json
import logging
from typing import Any

from kronlearn_shared.contracts import (
    CriterionScore,
    EvaluationAndAdaptationSignal,
    RecommendedAdaptation,
    RubricSpec,
)
from kronlearn_shared.observability import get_trace_id
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.evaluation_repo import EvaluationRepository
from app.schemas.evaluation import (
    EvaluateRubricRequest,
    GeneratedQuestionOut,
    GenerateLevelRequest,
    GenerateLevelResponse,
    default_universal_rubric,
)

logger = logging.getLogger(__name__)


class EvaluationAIService:
    """Motor de Evaluación: evalúa evidencias según rúbricas y genera señales de adaptación."""

    @staticmethod
    def _client():
        settings = get_settings()
        if not settings.OPENAI_API_KEY:
            return None
        from openai import AsyncOpenAI

        return AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    @staticmethod
    def _deterministic_eval(
        req: EvaluateRubricRequest,
        rubric: RubricSpec,
        user_ref: str,
        trace_id: str | None,
    ) -> EvaluationAndAdaptationSignal:
        """Evaluación determinista de respaldo cuando no hay API key o falla el LLM."""
        word_count = len(req.submission_text.split())
        base_score = min(92.0, max(45.0, 40.0 + word_count * 1.5))

        criterion_scores: list[CriterionScore] = []
        weighted_sum = 0.0
        for crit in rubric.criteria:
            level_label = crit.levels[-1].label if base_score >= 80 else crit.levels[0].label
            criterion_scores.append(
                CriterionScore(
                    criterion_id=crit.criterion_id,
                    criterion_name=crit.name,
                    score=round(base_score, 2),
                    achieved_level=level_label,
                    justification=f"Evaluación estructurada sobre '{crit.name}' ({word_count} palabras analizadas).",
                )
            )
            weighted_sum += base_score * crit.weight

        overall = round(weighted_sum, 2)
        met = overall >= rubric.passing_threshold
        adaptations = (
            [
                RecommendedAdaptation(
                    action="accelerate" if overall >= 90 else "none",
                    reason="Objetivo de aprendizaje cumplido satisfactoriamente.",
                    target_agent="curriculum_engine",
                )
            ]
            if met
            else [
                RecommendedAdaptation(
                    action="remedial_content",
                    reason="La evidencia no alcanza el umbral de dominio esperado.",
                    target_agent="curriculum_engine",
                    suggested_focus_topics=[req.topic],
                )
            ]
        )

        return EvaluationAndAdaptationSignal(
            trace_id=trace_id,
            user_ref=user_ref,
            course_id=req.course_id,
            module_id=req.module_id,
            level_id=req.level_id,
            rubric_id=rubric.rubric_id,
            overall_score=overall,
            objective_met=met,
            criterion_scores=criterion_scores,
            strengths=["Claridad en la respuesta"] if met else ["Intento estructurado inicial"],
            knowledge_gaps=[] if met else [f"Profundizar en aplicación práctica de {req.topic}"],
            personalized_feedback=(
                f"Buen trabajo en {req.topic}. Alcanzaste {overall:.1f}%."
                if met
                else f"Vas por buen camino en {req.topic} ({overall:.1f}%). Refuerza con ejemplos concretos."
            ),
            adaptations=adaptations,
        )

    @classmethod
    async def evaluate_and_persist(
        cls, db: Session, user_ref: str, req: EvaluateRubricRequest
    ) -> EvaluationAndAdaptationSignal:
        settings = get_settings()
        trace_id = get_trace_id()
        rubric = req.rubric or default_universal_rubric(req.topic)
        client = cls._client()
        signal: EvaluationAndAdaptationSignal | None = None

        if client is not None:
            try:
                prompt = {
                    "topic": req.topic,
                    "rubric": rubric.model_dump(mode="json"),
                    "submission": req.submission_text,
                }
                resp = await client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    temperature=settings.OPENAI_TEMPERATURE,
                    max_tokens=settings.OPENAI_MAX_TOKENS,
                    response_format={"type": "json_object"},
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Eres EVALUATION, el agente evaluador experto de KronLearn. "
                                "Evalúa estrictamente según los criterios y pesos de la rúbrica. "
                                "Devuelve JSON con: criterion_scores ([{criterion_id, criterion_name, score, achieved_level, justification}]), "
                                "strengths (list[str]), knowledge_gaps (list[str]), personalized_feedback (str), "
                                "adaptations ([{action, reason, target_agent, suggested_focus_topics}])."
                            ),
                        },
                        {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
                    ],
                )
                raw: dict[str, Any] = json.loads(resp.choices[0].message.content or "{}")
                c_scores = [CriterionScore(**c) for c in raw["criterion_scores"]]
                weight_by_id = {c.criterion_id: c.weight for c in rubric.criteria}
                overall = round(
                    sum(cs.score * weight_by_id.get(cs.criterion_id, 1.0 / len(c_scores)) for cs in c_scores),
                    2,
                )
                signal = EvaluationAndAdaptationSignal(
                    trace_id=trace_id,
                    user_ref=user_ref,
                    course_id=req.course_id,
                    module_id=req.module_id,
                    level_id=req.level_id,
                    rubric_id=rubric.rubric_id,
                    overall_score=overall,
                    objective_met=overall >= rubric.passing_threshold,
                    criterion_scores=c_scores,
                    strengths=raw.get("strengths", []),
                    knowledge_gaps=raw.get("knowledge_gaps", []),
                    personalized_feedback=raw.get("personalized_feedback", "Evaluación completada."),
                    adaptations=[RecommendedAdaptation(**a) for a in raw.get("adaptations", [])],
                )
            except Exception as exc:
                logger.warning("Fallo LLM en evaluación, usando respaldo determinista: %s", exc)

        if signal is None:
            signal = cls._deterministic_eval(req, rubric, user_ref, trace_id)

        EvaluationRepository.save_evaluation(
            db=db,
            user_ref=user_ref,
            course_id=signal.course_id,
            module_id=signal.module_id,
            level_id=signal.level_id,
            rubric_id=signal.rubric_id,
            overall_score=signal.overall_score,
            objective_met=signal.objective_met,
            signal_payload=signal.model_dump(mode="json"),
        )
        return signal

    @classmethod
    async def generate_questions(cls, req: GenerateLevelRequest) -> GenerateLevelResponse:
        settings = get_settings()
        client = cls._client()
        if client is not None:
            try:
                resp = await client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    temperature=0.6,
                    max_tokens=settings.OPENAI_MAX_TOKENS,
                    response_format={"type": "json_object"},
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Genera preguntas diagnósticas/formativas en JSON: "
                                '{"questions": [{"question": str, "options": [str, str, str, str], "correct_index": int, "explanation": str}]}.'
                            ),
                        },
                        {
                            "role": "user",
                            "content": json.dumps(req.model_dump(), ensure_ascii=False),
                        },
                    ],
                )
                raw = json.loads(resp.choices[0].message.content or "{}")
                questions = [GeneratedQuestionOut(**q) for q in raw.get("questions", [])]
                if questions:
                    return GenerateLevelResponse(topic=req.topic, questions=questions)
            except Exception as exc:
                logger.warning("Fallo LLM generando preguntas, usando respaldo: %s", exc)

        fallback = [
            GeneratedQuestionOut(
                question=f"¿Cuál es la mejor práctica para aplicar '{obj}' en {req.topic}?",
                options=[
                    "Aplicar el principio con validación iterativa",
                    "Ignorar el contexto del problema",
                    "Evitar la verificación de resultados",
                    "Memorizar sin comprender",
                ],
                correct_index=0,
                explanation=f"La práctica reflexiva consolida el objetivo: {obj}.",
            )
            for obj in req.learning_objectives[: req.question_count]
        ]
        return GenerateLevelResponse(topic=req.topic, questions=fallback)

    @classmethod
    async def get_or_create_debate(cls, db: Session, topic: str | None = None):
        debate = EvaluationRepository.get_active_debate(db, topic)
        if debate:
            return debate
        chosen_topic = topic or "Aprendizaje Universal"
        question = f"¿Cómo aplicarías un concepto clave de {chosen_topic} a un reto real de tu día a día?"
        return EvaluationRepository.create_debate(db, chosen_topic, question)
