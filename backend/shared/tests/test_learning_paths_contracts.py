"""Contratos de learning-paths y evaluation (kronlearn-shared 0.10.0): registro de rutas y validación estricta."""

import pytest
from pydantic import ValidationError

from kronlearn_shared.contracts import (
    CURRICULUM_ENDPOINTS,
    LEARNING_PATHS_ENDPOINTS,
    AvailableChallengesContract,
    CourseTreeContract,
    EvaluateLevelResultContract,
    LearningProgressSummaryContract,
    LevelApprovalContract,
    curriculum_url,
    learning_paths_url,
)
from kronlearn_shared.contracts.testing import assert_matches_contract


def test_learning_paths_url_and_registry():
    assert learning_paths_url("http://levels:8003/", "summary_me") == "http://levels:8003/api/v1/levels/me/summary"
    assert learning_paths_url("http://l", "approve_level", level_id="lvl%201") == (
        "http://l/api/v1/levels/internal/levels/lvl%201/approve"
    )
    for name, (method, path) in LEARNING_PATHS_ENDPOINTS.items():
        assert method in {"GET", "POST"} and path.startswith("/api/v1/levels/"), name
    with pytest.raises(KeyError):
        learning_paths_url("http://l", "certificaciones")  # la ruta de compatibilidad ya no existe


def test_curriculum_course_url_is_registered():
    assert curriculum_url("http://curriculum:8007/", "course_me", course_id="c%201") == (
        "http://curriculum:8007/api/v1/curriculum/courses/c%201"
    )
    assert set(CURRICULUM_ENDPOINTS) == {"course_me"}


def test_course_tree_uses_a_single_level_state():
    tree = {
        "course_id": "c1",
        "topic": "SQL",
        "title": "SQL práctico",
        "source": "blueprint",
        "certifiable": True,
        "completed": False,
        "levels": [{"id": "l1", "order_index": 1, "title": "SELECT", "passing_threshold": 70.0, "state": "passed", "best_score": 85.0}],
    }
    parsed = assert_matches_contract(CourseTreeContract, tree)
    assert parsed.levels[0].state == "passed" and parsed.levels[0].best_score == 85.0
    assert parsed.certificate_code is None
    with pytest.raises(ValidationError):
        CourseTreeContract.model_validate({**tree, "levels": [{**tree["levels"][0], "state": "unlocked"}]})
    with pytest.raises(ValidationError):
        CourseTreeContract.model_validate({**tree, "source": "catalogo"})


def test_summary_and_challenge_course_refs_are_minimal():
    summary = LearningProgressSummaryContract(user_ref="u1", levels_total=10, levels_passed=3)
    assert set(summary.model_dump()) == {
        "schema_version", "user_ref", "courses_total", "courses_completed", "levels_total", "levels_passed", "certificates",
    }
    available = AvailableChallengesContract.model_validate(
        {"topic": "SQL", "courses": [{"course_id": "c1", "title": "SQL práctico", "topic": "SQL"}]}
    )
    assert available.courses[0].course_id == "c1"
    with pytest.raises(ValidationError):  # el árbol completo ya no se reenvía a challenges
        AvailableChallengesContract.model_validate({"topic": "SQL", "courses": [{"course_id": "c1", "levels": []}]})


def test_evaluation_result_never_carries_the_answer_key():
    fields = set(EvaluateLevelResultContract.model_fields) | {
        f for f in EvaluateLevelResultContract.model_fields["question_results"].annotation.__args__[0].model_fields
    }
    assert not {"correct_option", "answer_key"} & fields
    with pytest.raises(ValidationError):
        LevelApprovalContract(user_ref="")


def test_generated_questions_are_validated_before_use():
    from kronlearn_shared.contracts import (
        EVALUATION_ENDPOINTS,
        GeneratedQuestionContract,
        QuestionGenerationResultContract,
        evaluation_url,
    )

    assert evaluation_url("http://evaluation:8006/", "generate_questions") == (
        "http://evaluation:8006/api/v1/evaluation/internal/questions/generate"
    )
    assert set(EVALUATION_ENDPOINTS) == {"generate_questions"}
    ok = GeneratedQuestionContract(
        question="¿Qué devuelve SELECT?", options=[" Filas ", "Nada"], correct_index=0, explanation="SELECT lee filas."
    )
    assert ok.options == ["Filas", "Nada"]
    for bad in (
        {"options": ["Filas", "filas"], "correct_index": 0},  # repetidas
        {"options": ["Filas", " "], "correct_index": 0},  # vacía
        {"options": ["Filas", "Nada"], "correct_index": 2},  # fuera de rango
    ):
        with pytest.raises(ValidationError):
            GeneratedQuestionContract(question="¿Qué devuelve SELECT?", explanation="SELECT lee filas.", **bad)
    with pytest.raises(ValidationError):
        QuestionGenerationResultContract(topic="SQL", source="plantilla", questions=[])


def test_catalog_courses_carry_their_certificate_review():
    from kronlearn_shared.contracts import CourseTreeContract, EvaluateLevelResultContract

    tree = CourseTreeContract(
        course_id="c1", topic="SQL", title="SQL", description="", source="catalog", certifiable=True,
        completed=True, certificate_review="rejected", certificate_review_note="Repite el nivel 3", levels=[],
    )
    assert tree.source == "catalog" and tree.certificate_review == "rejected"
    with pytest.raises(ValidationError):
        CourseTreeContract(
            course_id="c1", topic="SQL", title="SQL", description="", source="catalog", certifiable=True,
            completed=True, certificate_review="maybe", levels=[],
        )
    result = EvaluateLevelResultContract(
        level_id="l1", course_id="c1", score=100, threshold=70, passed=True, course_completed=True,
        feedback="ok", certificate_review="pending", certifiable=True, question_results=[],
    )
    assert result.certificate_code is None and result.certificate_review == "pending"
