"""Esquemas Pydantic v2 para Actividades, Progreso, Logros y Glosario."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ActivityCreate(BaseModel):
    level_id: str
    course_id: str | None = None
    topic: str | None = None
    title: str = Field(..., min_length=1, max_length=255)
    kind: Literal["lesson", "quiz", "case_study", "practice", "reflection", "debate"] = "practice"
    instructions: str = ""
    content_markdown: str | None = None
    estimated_minutes: int = Field(default=15, ge=1, le=240)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    level_id: str
    course_id: str | None = None
    topic: str | None = None
    title: str
    kind: str
    instructions: str
    content_markdown: str | None = None
    estimated_minutes: int
    metadata: dict[str, Any] = Field(default_factory=dict, alias="extra_metadata")
    created_at: datetime


class ProgressIn(BaseModel):
    progress_ratio: float = Field(..., ge=0.0, le=100.0)
    artifacts: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None


class ProgressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_ref: str
    activity_id: str
    progress_ratio: float
    artifacts: dict[str, Any]
    notes: str | None = None
    updated_at: datetime


class ProgressSummaryOut(BaseModel):
    user_ref: str
    learning_topic: str | None = None
    points: int
    modules_completed: int
    tier_name: str


class AchievementItemOut(BaseModel):
    level: int
    title: str
    required_points: int
    unlocked: bool
    certificate_issued: bool
    certificate_code: str | None = None


class AchievementsOut(BaseModel):
    points: int
    achievements: list[AchievementItemOut]


class CertificateIssueOut(BaseModel):
    success: bool
    message: str
    certificate_code: str | None = None


class GlossaryTermCreate(BaseModel):
    topic: str = Field(..., min_length=1, max_length=255)
    term: str = Field(..., min_length=1, max_length=255)
    definition: str = Field(..., min_length=1)
    course_id: str | None = None


class GlossaryWordOut(BaseModel):
    competencia: str
    palabra: str
    significado: str


class CompetenciaTreeOut(BaseModel):
    competencia: str
    palabras: list[GlossaryWordOut]
