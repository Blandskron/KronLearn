"""Esquemas del catálogo de instructores (auditoría learning-paths, Ciclo 5).

El borrador es permisivo (se guarda a medio escribir); publicar exige el contenido completo y lo valida con
``QuestionSeedIn`` (opciones no vacías y clave entre las opciones). Los esquemas de salida nunca envían la clave
a un estudiante: solo el autor la ve en su borrador.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_CATALOG_LEVELS = 20
MAX_QUESTIONS_PER_LEVEL = 50
OPTION_LETTERS = ("A", "B", "C", "D", "E", "F")

CatalogStatusLiteral = Literal["draft", "published", "archived"]
ReviewStatusLiteral = Literal["pending", "approved", "rejected"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CatalogQuestionDraft(_Strict):
    prompt: str = Field(default="", max_length=1000)
    # Letra → texto. Una opción vacía se descarta al publicar; la clave debe apuntar a una opción con texto.
    options: dict[str, str] = Field(default_factory=dict, max_length=len(OPTION_LETTERS))
    correct_option: str | None = Field(default=None, max_length=1)
    explanation: str = Field(default="", max_length=2000)

    @field_validator("options")
    @classmethod
    def _letters(cls, value: dict[str, str]) -> dict[str, str]:
        normalized = {k.strip().upper(): (v or "") for k, v in value.items()}
        if len(normalized) != len(value) or any(k not in OPTION_LETTERS for k in normalized):
            raise ValueError(f"Las opciones usan las letras {', '.join(OPTION_LETTERS)} sin repetir")
        return normalized

    @field_validator("correct_option")
    @classmethod
    def _key(cls, value: str | None) -> str | None:
        return value.strip().upper() or None if value else None


MAX_LESSON_CONTENT = 20000


class CatalogLevelDraft(_Strict):
    title: str = Field(default="", max_length=255)
    # Lectura de la lección en Markdown; llega al estudiante como actividad en activities al inscribirse.
    content_markdown: str = Field(default="", max_length=MAX_LESSON_CONTENT)
    estimated_minutes: int = Field(default=20, ge=1, le=600)
    learning_objectives: list[str] = Field(default_factory=list, max_length=12)
    passing_threshold: float = Field(default=70.0, ge=0.0, le=100.0)
    questions: list[CatalogQuestionDraft] = Field(default_factory=list, max_length=MAX_QUESTIONS_PER_LEVEL)


class CatalogCourseDraftIn(_Strict):
    topic: str = Field(..., min_length=2, max_length=255)
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(default="", max_length=4000)
    levels: list[CatalogLevelDraft] = Field(default_factory=list, max_length=MAX_CATALOG_LEVELS)


class CatalogVersionOut(BaseModel):
    version: int
    published_at: datetime
    enrollments: int


class CatalogAuthoringOut(BaseModel):
    """Lo que ve el autor: borrador con claves, versiones y lo que falta para publicar."""

    id: str
    topic: str
    title: str
    description: str
    status: CatalogStatusLiteral
    levels: list[CatalogLevelDraft]
    published_version: int | None
    has_unpublished_changes: bool
    versions: list[CatalogVersionOut]
    enrollments_total: int
    pending_reviews: int
    publish_issues: list[str]
    certifiable_when_published: bool
    updated_at: datetime


class CatalogAuthoringSummaryOut(BaseModel):
    id: str
    topic: str
    title: str
    status: CatalogStatusLiteral
    published_version: int | None
    has_unpublished_changes: bool
    enrollments_total: int
    pending_reviews: int
    updated_at: datetime


class CatalogPublicOut(BaseModel):
    """Un curso del catálogo para estudiantes: sin preguntas ni claves."""

    id: str
    topic: str
    title: str
    description: str
    version: int
    levels: list[str]
    certifiable: bool
    enrolled: bool
    course_id: str | None = None


class CertificateReviewOut(BaseModel):
    id: str
    course_id: str
    catalog_course_id: str
    course_title: str
    student_name: str
    average_score: float
    status: ReviewStatusLiteral
    note: str
    requested_at: datetime
    decided_at: datetime | None
    certificate_code: str | None


class ReviewDecisionIn(_Strict):
    note: str = Field(default="", max_length=1000)
