"""Pruebas E2E del ciclo cerrado Multi-Agente (Agente 1 <-> Agente 2 <-> Agente 3) en 6 temáticas universales."""

import pytest

from kronlearn_shared.contracts import (
    ActivitySpec,
    CourseBlueprint,
    CriterionScore,
    EvaluationAndAdaptationSignal,
    LearnerProfile,
    LevelSpec,
    ModuleSpec,
    RecommendedAdaptation,
    RubricCriterion,
    RubricLevel,
    RubricSpec,
)
from kronlearn_shared.orchestration import AgentAdapters, AgentOrchestrator
from kronlearn_shared.orchestration.quality import validate_pedagogical_coherence


GOLDEN_TOPICS = [
    ("Programación en Python", ["Dominar async/await", "Escribir pruebas con pytest"]),
    ("Finanzas Personales", ["Construir presupuesto 50/30/20", "Evaluar fondos de emergencia"]),
    ("Inglés de Negocios", ["Redactar correos ejecutivos", "Negociar en reuniones"]),
    ("Liderazgo", ["Facilitar retroalimentación constructiva", "Resolver conflictos de equipo"]),
    ("Inteligencia Artificial", ["Diseñar prompts estructurados", "Evaluar modelos open-weights"]),
    ("Matemáticas y Ciencias", ["Resolver ecuaciones diferenciales", "Diseñar experimentos controlados"]),
]


def _build_local_adapters(events_log: list[tuple[str, str]]) -> AgentAdapters:
    async def design_course(profile: LearnerProfile, trace_id: str) -> CourseBlueprint:
        rubric = RubricSpec(
            title=f"Rúbrica de {profile.target_topic}",
            passing_threshold=70.0,
            criteria=[
                RubricCriterion(
                    name="Dominio conceptual",
                    description=f"Comprende las bases de {profile.target_topic}",
                    weight=0.5,
                    levels=[
                        RubricLevel(label="Inicial", score=40.0, description="Básico"),
                        RubricLevel(label="Avanzado", score=95.0, description="Sólido"),
                    ],
                ),
                RubricCriterion(
                    name="Aplicación práctica",
                    description=f"Aplica {profile.target_topic} a un caso real",
                    weight=0.5,
                    levels=[
                        RubricLevel(label="Inicial", score=40.0, description="Parcial"),
                        RubricLevel(label="Avanzado", score=95.0, description="Completo"),
                    ],
                ),
            ],
        )
        return CourseBlueprint(
            trace_id=trace_id,
            user_ref=profile.user_ref,
            topic=profile.target_topic,
            title=f"Curso Adaptativo: {profile.target_topic}",
            description=f"Diseñado para ritmo {profile.pace}",
            target_profile_id=profile.profile_id,
            learning_outcomes=profile.learning_goals,
            modules=[
                ModuleSpec(
                    order=1,
                    title=f"Módulo 1: {profile.target_topic}",
                    description="Fundamentos y práctica",
                    levels=[
                        LevelSpec(
                            order=1,
                            title="Nivel Inicial",
                            learning_objectives=profile.learning_goals,
                            activities=[
                                ActivitySpec(
                                    title=f"Práctica guiada en {profile.target_topic}",
                                    kind="practice",
                                    instructions="Resuelve el caso planteado.",
                                    rubric_id=rubric.rubric_id,
                                )
                            ],
                            rubric=rubric,
                        )
                    ],
                )
            ],
        )

    async def evaluate_submission(
        profile: LearnerProfile,
        blueprint: CourseBlueprint,
        rubric: RubricSpec,
        submission_text: str,
        trace_id: str,
    ) -> EvaluationAndAdaptationSignal:
        is_strong = len(submission_text.split()) >= 12
        score = 92.0 if is_strong else 48.0
        action = "accelerate" if is_strong else "remedial_content"
        return EvaluationAndAdaptationSignal(
            trace_id=trace_id,
            user_ref=profile.user_ref,
            course_id=blueprint.course_id,
            module_id=blueprint.modules[0].module_id,
            level_id=blueprint.modules[0].levels[0].level_id,
            rubric_id=rubric.rubric_id,
            overall_score=score,
            objective_met=score >= rubric.passing_threshold,
            criterion_scores=[
                CriterionScore(
                    criterion_id=c.criterion_id,
                    criterion_name=c.name,
                    score=score,
                    achieved_level="Avanzado" if is_strong else "Inicial",
                    justification="Evaluación por rúbrica",
                )
                for c in rubric.criteria
            ],
            strengths=["Buena síntesis"] if is_strong else [],
            knowledge_gaps=[] if is_strong else [f"Refuerzo práctico en {profile.target_topic}"],
            personalized_feedback="Excelente dominio." if is_strong else "Reforcemos las bases.",
            adaptations=[
                RecommendedAdaptation(
                    action=action,
                    reason="Desempeño alto" if is_strong else "Brecha detectada",
                    target_agent="both",
                )
            ],
        )

    async def update_profile(
        profile: LearnerProfile, signal: EvaluationAndAdaptationSignal, trace_id: str
    ) -> LearnerProfile:
        updated = profile.model_copy(deep=True)
        updated.trace_id = trace_id
        if signal.adaptations[0].action == "remedial_content":
            updated.pace = "relaxed"
        else:
            updated.pace = "intensive"
        return updated

    async def recalibrate(
        profile: LearnerProfile, signal: EvaluationAndAdaptationSignal, trace_id: str
    ) -> CourseBlueprint:
        bp = await design_course(profile, trace_id)
        bp.title = f"Ruta Recalibrada ({signal.adaptations[0].action}): {profile.target_topic}"
        return bp

    async def notify(user_ref: str, notif_type: str, payload: dict, trace_id: str) -> None:
        events_log.append((notif_type, trace_id))

    return AgentAdapters(
        design_course=design_course,
        evaluate_submission=evaluate_submission,
        update_profile_from_signal=update_profile,
        recalibrate_course=recalibrate,
        notify_user=notify,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("topic,goals", GOLDEN_TOPICS)
async def test_closed_loop_multi_agent_golden_dataset(topic: str, goals: list[str]):
    events_log: list[tuple[str, str]] = []
    orchestrator = AgentOrchestrator(adapters=_build_local_adapters(events_log))

    # Agente 1 -> Agente 2
    profile = LearnerProfile(
        user_ref="student-e2e",
        target_topic=topic,
        learning_goals=goals,
        prior_knowledge_level="beginner",
        pace="moderate",
    )
    blueprint, _ = await orchestrator.start_journey(profile)
    assert blueprint.topic == topic
    assert validate_pedagogical_coherence(blueprint) == []

    # Caso A: Evidencia débil -> Agente 3 dispara bucle remedial hacia Agentes 1 y 2
    weak_res = await orchestrator.evaluate_and_adapt(profile, blueprint, submission_text="respuesta corta")
    assert weak_res.evaluation_signal is not None
    assert weak_res.evaluation_signal.objective_met is False
    assert weak_res.adapted_profile is not None
    assert weak_res.adapted_profile.pace == "relaxed"
    assert weak_res.recalibrated_course is not None
    assert "remedial_content" in weak_res.recalibrated_course.title

    # Caso B: Evidencia sólida -> Agente 3 dispara aceleración hacia Agentes 1 y 2
    strong_text = " ".join(["evidencia"] * 15)
    strong_res = await orchestrator.evaluate_and_adapt(profile, blueprint, submission_text=strong_text)
    assert strong_res.evaluation_signal is not None
    assert strong_res.evaluation_signal.objective_met is True
    assert strong_res.adapted_profile is not None
    assert strong_res.adapted_profile.pace == "intensive"

    # Trazabilidad completa con el mismo trace_id
    assert len(strong_res.traces) >= 4
    assert all(t.trace_id == profile.trace_id and t.schema_valid for t in strong_res.traces)
    assert any(evt[0] == "course_designed" for evt in events_log)
    assert any(evt[0] == "route_adapted" for evt in events_log)
