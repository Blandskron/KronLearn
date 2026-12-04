"""Esquemas Pydantic v2 para Motor de Evaluación (Evaluación y Seguimiento) y Debates."""

from datetime import datetime
from typing import Literal

from kronlearn_shared.contracts import EvaluationAndAdaptationSignal, RubricCriterion, RubricLevel, RubricSpec
from pydantic import BaseModel, ConfigDict, Field


def default_universal_rubric(topic: str = "General") -> RubricSpec:
    """Rúbrica base cuando el cliente no adjunta una rúbrica explícita."""
    return RubricSpec(
        title=f"Rúbrica de comprensión y aplicación: {topic}",
        passing_threshold=70.0,
        evaluation_methodology="rubric_open",
        criteria=[
            RubricCriterion(
                name="Comprensión conceptual",
                description="Explica con precisión los conceptos fundamentales del tema.",
                weight=0.5,
                levels=[
                    RubricLevel(label="Inicial", score=40.0, description="Comprensión parcial"),
                    RubricLevel(label="Competente", score=75.0, description="Comprensión sólida"),
                    RubricLevel(label="Avanzado", score=95.0, description="Dominio profundo"),
                ],
            ),
            RubricCriterion(
                name="Aplicación práctica",
                description="Aplica el conocimiento a ejemplos o resolución de problemas.",
                weight=0.5,
                levels=[
                    RubricLevel(label="Inicial", score=40.0, description="Aplicación limitada"),
                    RubricLevel(label="Competente", score=75.0, description="Aplicación correcta"),
                    RubricLevel(label="Avanzado", score=95.0, description="Transferencia creativa"),
                ],
            ),
        ],
    )


class EvaluateRubricRequest(BaseModel):
    course_id: str = Field(default="default-course", max_length=64)
    module_id: str = Field(default="default-module", max_length=64)
    level_id: str = Field(default="default-level", max_length=64)
    topic: str = Field(default="Aprendizaje General", min_length=1, max_length=255)
    submission_text: str = Field(..., min_length=1, max_length=10000)
    rubric: RubricSpec | None = None


class GenerateLevelRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    learning_objectives: list[str] = Field(..., min_length=1)
    prior_knowledge_level: str = "beginner"
    question_count: int = Field(default=5, ge=1, le=20)


class GeneratedQuestionOut(BaseModel):
    question: str
    options: list[str]
    correct_index: int
    explanation: str


class GenerateLevelResponse(BaseModel):
    topic: str
    questions: list[GeneratedQuestionOut]


class DebateAnswerCreate(BaseModel):
    content: str = Field(..., min_length=2, max_length=2000)
    topic: str = "Aprendizaje Universal"


class DebateAnswerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_ref: str
    author_name: str
    content: str
    created_at: datetime


class DebatePromptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    topic: str
    question_text: str
    created_at: datetime
    answers: list[DebateAnswerOut] = Field(default_factory=list)


class AppealOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    evaluation_id: str
    user_ref: str
    reason: str
    status: str
    reviewer_ref: str | None = None
    resolution_note: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime


class AppealResolveRequest(BaseModel):
    status: Literal["approved", "rejected", "resolved"]
    resolution_note: str | None = Field(default=None, max_length=2000)


class PeerReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    evaluation_id: str
    reviewer_ref: str
    clarity_score: float
    depth_score: float
    overall_score: float
    feedback: str
    created_at: datetime


__all__ = [
    "AppealOut",
    "AppealResolveRequest",
    "DebateAnswerCreate",
    "DebateAnswerOut",
    "DebatePromptOut",
    "EvaluateRubricRequest",
    "EvaluationAndAdaptationSignal",
    "GenerateLevelRequest",
    "GenerateLevelResponse",
    "GeneratedQuestionOut",
    "PeerReviewOut",
    "default_universal_rubric",
]
