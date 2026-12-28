"""Esquemas Pydantic v2 para Motor Curricular (Diseño de Curso), Revisión y QuickTraining."""

from datetime import datetime
from typing import Literal

from kronlearn_shared.contracts import CourseBlueprint, EvaluationAndAdaptationSignal, LearnerProfile
from pydantic import BaseModel, ConfigDict, Field


class ApproveLevelRequest(BaseModel):
    user_ref: str = Field(..., min_length=1)
    decision: Literal["approved", "rejected", "needs_revision"]
    reviewer_note: str | None = None
    title: str = "Nivel"
    description: str = ""


class ApproveLevelResponse(BaseModel):
    level_id: str
    decision: str
    next_level_triggered: bool
    ai_summary: str
    suggestions: list[str]


class CurriculumReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    level_id: str
    user_ref: str
    decision: str
    reviewer_note: str | None = None
    ai_feedback: dict
    created_at: datetime


class GenerateRouteRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    learning_goals: list[str] = Field(default_factory=lambda: ["Dominar fundamentos y práctica"])
    prior_knowledge_level: Literal["none", "beginner", "intermediate", "advanced"] = "beginner"
    pace: Literal["relaxed", "moderate", "intensive"] = "moderate"
    language: str = Field(default="es", min_length=2, max_length=10)


class CourseRecalibrationIn(BaseModel):
    """`learner_profile` se acepta por compatibilidad pero se ignora: el perfil se lee de learner-profile."""

    evaluation_signal: EvaluationAndAdaptationSignal
    learner_profile: dict | None = None


class QuickTrainingCreate(BaseModel):
    topic: str = Field(default="General", min_length=1, max_length=255)
    title: str = Field(..., min_length=1, max_length=255)
    question: str = Field(..., min_length=1)
    option_a: str = Field(..., min_length=1, max_length=500)
    option_b: str = Field(..., min_length=1, max_length=500)
    option_c: str = Field(..., min_length=1, max_length=500)
    option_d: str = Field(..., min_length=1, max_length=500)
    correct_option: Literal["A", "B", "C", "D"]


class QuickTrainingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    topic: str
    title: str
    question: str
    option_a: str = Field(..., min_length=1, max_length=500)
    option_b: str = Field(..., min_length=1, max_length=500)
    option_c: str = Field(..., min_length=1, max_length=500)
    option_d: str = Field(..., min_length=1, max_length=500)
    active: bool
    created_at: datetime


class QuickTrainingUpdate(BaseModel):
    topic: str | None = Field(default=None, min_length=1, max_length=255)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    question: str | None = Field(default=None, min_length=1)
    option_a: str | None = Field(default=None, min_length=1, max_length=500)
    option_b: str | None = Field(default=None, min_length=1, max_length=500)
    option_c: str | None = Field(default=None, min_length=1, max_length=500)
    option_d: str | None = Field(default=None, min_length=1, max_length=500)
    correct_option: Literal["A", "B", "C", "D"] | None = None
    active: bool | None = None


class QuickTrainingAnswerIn(BaseModel):
    selected_option: Literal["A", "B", "C", "D"]


class QuickTrainingAnswerOut(BaseModel):
    training_id: str
    correct: bool
    correct_option: str


__all__ = [
    "ApproveLevelRequest",
    "ApproveLevelResponse",
    "CourseBlueprint",
    "CurriculumReviewOut",
    "GenerateRouteRequest",
    "LearnerProfile",
    "QuickTrainingAnswerIn",
    "QuickTrainingAnswerOut",
    "QuickTrainingCreate",
    "QuickTrainingOut",
    "QuickTrainingUpdate",
]
