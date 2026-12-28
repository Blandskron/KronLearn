"""Contratos compartidos de Actividades, Glosario y Política de Certificación."""

from typing import Any, Literal

from pydantic import Field

from kronlearn_shared.contracts.base import KronLearnBaseModel

MIN_LESSONS_FOR_CERTIFICATE = 10
MIN_QUESTIONS_PER_LEVEL = 10

ActivityKind = Literal["lesson", "quiz", "case_study", "practice", "reflection", "debate"]


class ActivitySyncItem(KronLearnBaseModel):
    """Actividad a sincronizar desde un CourseBlueprint hacia activities-service."""

    level_id: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=255)
    kind: ActivityKind = "practice"
    instructions: str = ""
    content_markdown: str | None = None
    estimated_minutes: int = Field(default=15, ge=1, le=240)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ActivityBatchSyncIn(KronLearnBaseModel):
    """Payload de sincronización en lote de actividades de un curso."""

    course_id: str = Field(..., min_length=1, max_length=64)
    topic: str = Field(..., min_length=1, max_length=255)
    activities: list[ActivitySyncItem] = Field(..., min_length=1, max_length=200)


class GlossarySyncItem(KronLearnBaseModel):
    """Término de glosario a sincronizar de forma idempotente."""

    term: str = Field(..., min_length=1, max_length=255)
    definition: str = Field(..., min_length=1, max_length=4000)


class GlossaryBatchSyncIn(KronLearnBaseModel):
    """Payload de sincronización en lote de términos de glosario por curso/tema."""

    course_id: str | None = Field(default=None, max_length=64)
    topic: str = Field(..., min_length=1, max_length=255)
    terms: list[GlossarySyncItem] = Field(..., min_length=1, max_length=200)
