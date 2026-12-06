"""Esquemas Pydantic v2 para Actividades, Progreso, Logros y Glosario."""

from datetime import datetime
import json
from typing import Any

from kronlearn_shared.contracts import ActivityKind
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

MAX_JSON_PAYLOAD_BYTES = 16_384


def _validate_json_size(value: dict[str, Any], field_name: str) -> dict[str, Any]:
    encoded = json.dumps(value, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_JSON_PAYLOAD_BYTES:
        raise ValueError(f"El campo '{field_name}' excede el límite permitido de {MAX_JSON_PAYLOAD_BYTES} bytes")
    return value


class ActivityCreate(BaseModel):
    level_id: str = Field(..., min_length=1, max_length=64)
    course_id: str | None = Field(default=None, max_length=64)
    topic: str | None = Field(default=None, max_length=255)
    title: str = Field(..., min_length=1, max_length=255)
    kind: ActivityKind = "practice"
    instructions: str = Field(default="", max_length=10_000)
    content_markdown: str | None = Field(default=None, max_length=50_000)
    estimated_minutes: int = Field(default=15, ge=1, le=240)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("metadata")
    @classmethod
    def check_metadata_size(cls, v: dict[str, Any]) -> dict[str, Any]:
        return _validate_json_size(v, "metadata")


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
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias="extra_metadata",
        serialization_alias="metadata",
    )
    created_at: datetime


class ProgressIn(BaseModel):
    progress_ratio: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        validation_alias=AliasChoices("progress_ratio", "progress_percentage"),
    )
    artifacts: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("artifacts")
    @classmethod
    def check_artifacts_size(cls, v: dict[str, Any]) -> dict[str, Any]:
        return _validate_json_size(v, "artifacts")


class ProgressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_ref: str
    activity_id: str
    progress_ratio: float
    artifacts: dict[str, Any]
    notes: str | None = None
    updated_at: datetime


class ActivityWithProgressOut(ActivityOut):
    my_progress: ProgressOut | None = None


class ActivityBatchSyncOut(BaseModel):
    synced_count: int
    items: list[ActivityOut]


class GlossaryBatchSyncOut(BaseModel):
    synced_count: int
    topic: str
    terms: list["GlossaryWordOut"]


class ProgressSummaryOut(BaseModel):
    user_ref: str
    learning_topic: str | None = None
    points: int
    courses_completed: int = 0
    levels_completed: int = 0
    activities_completed: int = 0
    activities_in_progress: int = 0
    average_activity_progress: float = 0.0
    tier_name: str
    degraded_services: list[str] = Field(default_factory=list)


class AchievementItemOut(BaseModel):
    level: int
    title: str
    required_points: int
    unlocked: bool
    badge_code: str | None = None
    certificate_issued: bool = False
    certificate_code: str | None = None


class AchievementsOut(BaseModel):
    points: int
    achievements: list[AchievementItemOut]
    degraded_services: list[str] = Field(default_factory=list)


class CertificateIssueOut(BaseModel):
    success: bool
    message: str
    badge_code: str | None = None
    certificate_code: str | None = None


class GlossaryTermCreate(BaseModel):
    topic: str = Field(..., min_length=1, max_length=255)
    term: str = Field(..., min_length=1, max_length=255)
    definition: str = Field(..., min_length=1, max_length=4000)
    course_id: str | None = Field(default=None, max_length=64)


class GlossaryWordOut(BaseModel):
    id: str | None = None
    competencia: str
    palabra: str
    significado: str


class CompetenciaTreeOut(BaseModel):
    competencia: str
    palabras: list[GlossaryWordOut]


class FlashcardReviewIn(BaseModel):
    quality: int = Field(..., ge=1, le=5)


class FlashcardOut(BaseModel):
    term_id: str
    topic: str
    term: str
    definition: str
    repetitions: int
    interval_days: int
    ease_factor: float
    next_review_at: datetime
    is_due: bool
