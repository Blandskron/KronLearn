"""Tests unitarios de los contratos compartidos entre los 3 Agentes de IA."""

import pytest
from pydantic import ValidationError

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


def _sample_rubric() -> RubricSpec:
    return RubricSpec(
        title="Rúbrica de Python Asíncrono",
        passing_threshold=75.0,
        criteria=[
            RubricCriterion(
                name="Uso de asyncio",
                description="Aplica async/await correctamente",
                weight=0.6,
                levels=[
                    RubricLevel(label="Inicial", score=40.0, description="Uso parcial"),
                    RubricLevel(label="Avanzado", score=95.0, description="Uso idiomático"),
                ],
            ),
            RubricCriterion(
                name="Manejo de errores",
                description="Gestiona excepciones en corrutinas",
                weight=0.4,
                levels=[
                    RubricLevel(label="Inicial", score=40.0, description="Sin try/except"),
                    RubricLevel(label="Avanzado", score=95.0, description="Captura explícita"),
                ],
            ),
        ],
    )


def test_learner_profile_universal_topic():
    profile = LearnerProfile(
        user_ref="user-123",
        target_topic="Programación asíncrona en Python",
        learning_goals=["Dominar asyncio", "Evitar race conditions"],
        age=28,
        age_band="adult",
        prior_knowledge_level="intermediate",
    )
    assert profile.target_topic == "Programación asíncrona en Python"
    assert profile.schema_version == "1.0.0"
    assert profile.profile_id


def test_rubric_rejects_invalid_weights():
    with pytest.raises(ValidationError):
        RubricSpec(
            title="Rúbrica inválida",
            criteria=[
                RubricCriterion(
                    name="Criterio 1",
                    description="Desc",
                    weight=0.3,
                    levels=[
                        RubricLevel(label="Bajo", score=30, description="Bajo"),
                        RubricLevel(label="Alto", score=90, description="Alto"),
                    ],
                )
            ],
        )


def test_course_blueprint_and_evaluation_signal():
    rubric = _sample_rubric()
    course = CourseBlueprint(
        user_ref="user-123",
        topic="Python Asíncrono",
        title="Curso de Concurrencia Moderna",
        description="Ruta personalizada de asyncio",
        target_profile_id="prof-1",
        learning_outcomes=["Implementar tareas concurrentes seguras"],
        modules=[
            ModuleSpec(
                order=1,
                title="Fundamentos de Event Loop",
                description="Corrutinas y Tasks",
                levels=[
                    LevelSpec(
                        order=1,
                        title="Primeras corrutinas",
                        learning_objectives=["Crear y esperar corrutinas"],
                        activities=[
                            ActivitySpec(
                                title="Laboratorio gather",
                                kind="practice",
                                instructions="Ejecuta 3 corrutinas en paralelo",
                                rubric_id=rubric.rubric_id,
                            )
                        ],
                        rubric=rubric,
                    )
                ],
            )
        ],
    )

    signal = EvaluationAndAdaptationSignal(
        user_ref="user-123",
        course_id=course.course_id,
        module_id=course.modules[0].module_id,
        level_id=course.modules[0].levels[0].level_id,
        rubric_id=rubric.rubric_id,
        overall_score=82.0,
        objective_met=True,
        criterion_scores=[
            CriterionScore(
                criterion_id=rubric.criteria[0].criterion_id,
                criterion_name="Uso de asyncio",
                score=85.0,
                achieved_level="Avanzado",
                justification="Uso correcto de asyncio.gather",
            )
        ],
        strengths=["Buen manejo de concurrencia"],
        knowledge_gaps=["Faltó timeout explícito"],
        personalized_feedback="Excelente avance, refuerza asyncio.wait_for.",
        adaptations=[
            RecommendedAdaptation(
                action="accelerate",
                reason="Superó el umbral con holgura",
                target_agent="curriculum_engine",
            )
        ],
    )
    assert signal.objective_met is True
    assert signal.adaptations[0].action == "accelerate"
