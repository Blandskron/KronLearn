"""Esquemas Pydantic v2 para Motor de Perfilamiento (Perfilamiento y Diagnóstico Universal)."""

from typing import Literal

from kronlearn_shared.contracts import LearnerProfile
from pydantic import BaseModel, ConfigDict, Field, field_validator


def age_to_band(age: int | None) -> Literal["child", "teen", "young_adult", "adult", "senior", "unspecified"]:
    if age is None:
        return "unspecified"
    if age < 13:
        return "child"
    if age < 18:
        return "teen"
    if age < 26:
        return "young_adult"
    if age < 60:
        return "adult"
    return "senior"


class ProfileInitRequest(BaseModel):
    full_name: str | None = None
    country: str | None = None
    age: int | None = Field(default=None, ge=5, le=120)
    target_topic: str = Field(..., min_length=2, description="Qué desea aprender el usuario")
    learning_goals: list[str] = Field(default_factory=lambda: ["Comprender y aplicar el tema"])
    prior_knowledge_level: Literal["none", "beginner", "intermediate", "advanced"] = "beginner"
    experience_summary: str | None = None
    interests: list[str] = Field(default_factory=list)
    motivations: list[str] = Field(default_factory=list)
    preferred_modalities: list[Literal["reading", "interactive", "quiz", "case_study", "project", "dialogue"]] = Field(
        default_factory=lambda: ["interactive", "quiz"]
    )
    pace: Literal["relaxed", "moderate", "intensive"] = "moderate"
    language: str = "es"
    parental_consent_token: str | None = Field(
        default=None,
        description="Autorización parental verificable requerida para menores de edad",
    )


class DiagnosticScenarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_index: int
    title: str
    description: str
    option_a: str
    option_b: str
    option_c: str


class ProfileInitResponse(BaseModel):
    learner_profile: LearnerProfile
    scenarios: list[DiagnosticScenarioOut]


class DiagnosticAnswerItem(BaseModel):
    scenario_id: str
    selected_option: Literal["A", "B", "C", "a", "b", "c"]

    @field_validator("selected_option", mode="before")
    @classmethod
    def normalize_option(cls, value: object) -> object:
        if isinstance(value, str):
            clean = value.strip().lower()
            mapping = {"option_a": "A", "option_b": "B", "option_c": "C", "a": "A", "b": "B", "c": "C"}
            return mapping.get(clean, value)
        return value


class DiagnosticAnswersRequest(BaseModel):
    answers: list[DiagnosticAnswerItem] = Field(..., min_length=1)


class ProfileFeedbackResponse(BaseModel):
    learner_profile: LearnerProfile
    diagnostic_summary: str
    recommended_starting_focus: list[str]
    outbox_event_id: str


class UpdateFromIARequest(BaseModel):
    user_ref: str = Field(..., min_length=1)
    prior_knowledge_level: Literal["none", "beginner", "intermediate", "advanced"] | None = None
    pace: Literal["relaxed", "moderate", "intensive"] | None = None
    emotional_state: str | None = None
    additional_interests: list[str] = Field(default_factory=list)
    notes: str | None = None


__all__ = [
    "DiagnosticAnswerItem",
    "DiagnosticAnswersRequest",
    "DiagnosticScenarioOut",
    "LearnerProfile",
    "ProfileFeedbackResponse",
    "ProfileInitRequest",
    "ProfileInitResponse",
    "UpdateFromIARequest",
    "age_to_band",
]
