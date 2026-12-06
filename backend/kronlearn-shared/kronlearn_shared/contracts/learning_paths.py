"""Contratos de learning-paths: árbol de cursos, evaluación de nivel, resumen de progreso y aprobación interna.

- ``CourseTreeContract`` es la vista del estudiante de sus cursos (frontend). El estado de cada nivel es un
  único enum (``LevelStateLiteral``) en vez de banderas que pueden contradecirse.
- ``LearningProgressSummaryContract`` es la vista mínima para otros servicios (activities): conteos, sin
  títulos ni puntajes por nivel.
- ``CourseRefContract`` identifica un curso para asociarlo a otra entidad (un reto en challenges).
- ``LEARNING_PATHS_ENDPOINTS`` registra las rutas que usan otros servicios; la suite del proveedor
  verifica que existen y responden con estos modelos.
"""

from datetime import datetime
from typing import Literal

from pydantic import Field

from kronlearn_shared.contracts.base import KronLearnBaseModel

LEARNING_PATHS_CONTRACT_VERSION = "1.0.0"

# locked: faltan niveles previos · available: se puede rendir · in_progress: rendido sin aprobar · passed: aprobado
LevelStateLiteral = Literal["locked", "available", "in_progress", "passed"]
# blueprint: generado desde la ruta de curriculum (otorga puntos y certificado) · authoring: curso de práctica
# catalog: copia de una versión publicada del catálogo de un instructor (certifica con revisión del instructor)
CourseSourceLiteral = Literal["blueprint", "authoring", "catalog"]
# Revisión del certificado de un curso de catálogo completado (Ciclo 5)
CertificateReviewLiteral = Literal["pending", "approved", "rejected"]


class LevelNodeContract(KronLearnBaseModel):
    id: str
    order_index: int = Field(..., ge=1)
    title: str
    passing_threshold: float = Field(..., ge=0.0, le=100.0)
    state: LevelStateLiteral
    # Mejor puntaje del estudiante en el nivel; None si nunca lo rindió.
    best_score: float | None = Field(default=None, ge=0.0, le=100.0)


class CourseTreeContract(KronLearnBaseModel):
    schema_version: str = LEARNING_PATHS_CONTRACT_VERSION
    course_id: str
    topic: str
    title: str
    description: str = ""
    source: CourseSourceLiteral
    # Origen de las preguntas (Ciclo 3): llm, mixed (completadas con plantillas) o template. None = curso previo.
    question_source: Literal["llm", "mixed", "template"] | None = None
    certifiable: bool
    # Solo cursos de catálogo completados: estado de la revisión del instructor y su comentario al rechazar.
    certificate_review: CertificateReviewLiteral | None = None
    certificate_review_note: str | None = None
    completed: bool
    completed_at: datetime | None = None
    certificate_code: str | None = None
    levels: list[LevelNodeContract] = Field(default_factory=list)


class CourseRefContract(KronLearnBaseModel):
    """Referencia mínima a un curso del estudiante (sin progreso)."""

    course_id: str
    title: str
    topic: str


class LearningProgressSummaryContract(KronLearnBaseModel):
    schema_version: str = LEARNING_PATHS_CONTRACT_VERSION
    user_ref: str
    courses_total: int = Field(default=0, ge=0)
    courses_completed: int = Field(default=0, ge=0)
    levels_total: int = Field(default=0, ge=0)
    levels_passed: int = Field(default=0, ge=0)
    certificates: int = Field(default=0, ge=0)


class QuestionResultContract(KronLearnBaseModel):
    """Resultado de una pregunta tras evaluar: acierto y explicación, nunca la letra correcta."""

    question_id: str
    correct: bool
    explanation: str = ""


class EvaluateLevelResultContract(KronLearnBaseModel):
    schema_version: str = LEARNING_PATHS_CONTRACT_VERSION
    level_id: str
    course_id: str
    score: float = Field(..., ge=0.0, le=100.0)
    threshold: float = Field(..., ge=0.0, le=100.0)
    passed: bool
    course_completed: bool
    feedback: str
    certificate_code: str | None = None
    # Curso de catálogo completado: el certificado espera la revisión del instructor (pending).
    certificate_review: CertificateReviewLiteral | None = None
    # False en cursos de práctica: no otorgan puntos ni certificado.
    certifiable: bool = True
    question_results: list[QuestionResultContract] = Field(default_factory=list)


class LevelApprovalContract(KronLearnBaseModel):
    """Aprobación pedagógica de un nivel (curriculum → learning-paths)."""

    user_ref: str = Field(..., min_length=1, max_length=128)
    reviewer_ref: str | None = Field(default=None, max_length=128)
    note: str | None = Field(default=None, max_length=1000)


class LevelApprovalResultContract(KronLearnBaseModel):
    level_id: str
    user_ref: str
    next_level_id: str | None = None


LEARNING_PATHS_ENDPOINTS: dict[str, tuple[str, str]] = {
    "me": ("GET", "/api/v1/levels/me"),
    "summary_me": ("GET", "/api/v1/levels/me/summary"),
    "approve_level": ("POST", "/api/v1/levels/internal/levels/{level_id}/approve"),
}


def learning_paths_url(base_url: str, endpoint: str, **path_params: str) -> str:
    """URL absoluta de una ruta registrada; los parámetros de ruta deben venir ya codificados."""
    _, path = LEARNING_PATHS_ENDPOINTS[endpoint]
    return base_url.rstrip("/") + path.format(**path_params)
