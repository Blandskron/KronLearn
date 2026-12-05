"""Esquemas Pydantic v2 del Motor de Perfilamiento (perfil, diagnóstico y rectificación)."""

from typing import Literal

from kronlearn_shared.contracts import LearnerProfile, ProfileSummaryContract
from pydantic import BaseModel, ConfigDict, Field, field_validator

KnowledgeLevel = Literal["none", "beginner", "intermediate", "advanced"]
Pace = Literal["relaxed", "moderate", "intensive"]
Modality = Literal["reading", "interactive", "quiz", "case_study", "project", "dialogue"]
ShortText = Field(min_length=1, max_length=200)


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


def _clean_list(values: list[str]) -> list[str]:
    """Quita vacíos y duplicados conservando el orden."""
    return list(dict.fromkeys(v.strip() for v in values if v and v.strip()))


class ProfileInitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, max_length=128)
    country: str | None = Field(default=None, max_length=64)
    # Obligatoria para aplicar la edad mínima; solo se guarda el tramo (`age_band`), no la edad exacta.
    age: int = Field(..., ge=5, le=120)
    target_topic: str = Field(..., min_length=2, max_length=255, description="Qué desea aprender el usuario")
    learning_goals: list[str] = Field(default_factory=lambda: ["Comprender y aplicar el tema"], max_length=10)
    prior_knowledge_level: KnowledgeLevel = "beginner"
    experience_summary: str | None = Field(default=None, max_length=1000)
    interests: list[str] = Field(default_factory=list, max_length=20)
    motivations: list[str] = Field(default_factory=list, max_length=20)
    preferred_modalities: list[Modality] = Field(default_factory=lambda: ["interactive", "quiz"], max_length=6)
    pace: Pace = "moderate"
    language: str = Field(default="es", min_length=2, max_length=10)

    @field_validator("learning_goals", "interests", "motivations")
    @classmethod
    def _bounded_items(cls, values: list[str]) -> list[str]:
        cleaned = _clean_list(values)
        if any(len(v) > 200 for v in cleaned):
            raise ValueError("Cada elemento admite hasta 200 caracteres")
        return cleaned

    @field_validator("learning_goals")
    @classmethod
    def _at_least_one_goal(cls, values: list[str]) -> list[str]:
        return values or ["Comprender y aplicar el tema"]


class ProfileUpdateRequest(BaseModel):
    """Rectificación (ARCO): corrige datos del perfil sin repetir el diagnóstico."""

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, max_length=128)
    country: str | None = Field(default=None, max_length=64)
    target_topic: str | None = Field(default=None, min_length=2, max_length=255)
    learning_goals: list[str] | None = Field(default=None, min_length=1, max_length=10)
    prior_knowledge_level: KnowledgeLevel | None = None
    experience_summary: str | None = Field(default=None, max_length=1000)
    interests: list[str] | None = Field(default=None, max_length=20)
    motivations: list[str] | None = Field(default=None, max_length=20)
    preferred_modalities: list[Modality] | None = Field(default=None, min_length=1, max_length=6)
    pace: Pace | None = None
    language: str | None = Field(default=None, min_length=2, max_length=10)

    @field_validator("learning_goals", "interests", "motivations")
    @classmethod
    def _bounded_items(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return None
        cleaned = _clean_list(values)
        if any(len(v) > 200 for v in cleaned):
            raise ValueError("Cada elemento admite hasta 200 caracteres")
        return cleaned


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


class DiagnosticStateOut(BaseModel):
    """Escenarios pendientes para retomar un diagnóstico interrumpido."""

    status: Literal["draft", "diagnosed"]
    scenarios: list[DiagnosticScenarioOut]


class DiagnosticAnswerItem(BaseModel):
    scenario_id: str = Field(..., min_length=1, max_length=36)
    selected_option: Literal["A", "B", "C"]

    @field_validator("selected_option", mode="before")
    @classmethod
    def normalize_option(cls, value: object) -> object:
        if isinstance(value, str):
            clean = value.strip().lower()
            mapping = {"option_a": "A", "option_b": "B", "option_c": "C", "a": "A", "b": "B", "c": "C"}
            return mapping.get(clean, value)
        return value


class DiagnosticAnswersRequest(BaseModel):
    answers: list[DiagnosticAnswerItem] = Field(..., min_length=1, max_length=10)


class ProfileFeedbackResponse(BaseModel):
    learner_profile: LearnerProfile
    diagnostic_summary: str
    recommended_starting_focus: list[str]


__all__ = [
    "DiagnosticAnswerItem",
    "DiagnosticAnswersRequest",
    "DiagnosticScenarioOut",
    "DiagnosticStateOut",
    "LearnerProfile",
    "ProfileFeedbackResponse",
    "ProfileInitRequest",
    "ProfileInitResponse",
    "ProfileSummaryContract",
    "ProfileUpdateRequest",
    "age_to_band",
]
