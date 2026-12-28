"""Esquemas Pydantic v2 para KRONLEARN-LEVELS-SERVICE."""

from kronlearn_shared.contracts import (
    CourseTreeContract,
    EvaluateLevelResultContract,
    LearningProgressSummaryContract,
    LevelNodeContract,
    QuestionResultContract,
)
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class QuestionSeedIn(BaseModel):
    prompt: str = Field(..., min_length=1)
    options: dict[str, str] = Field(..., min_length=2, max_length=6)
    correct_option: str = Field(..., min_length=1, max_length=4)
    explanation: str = ""

    @field_validator("options")
    @classmethod
    def _normalize_options(cls, value: dict[str, str]) -> dict[str, str]:
        normalized = {k.strip().upper(): v for k, v in value.items() if k.strip()}
        if len(normalized) != len(value):
            raise ValueError("Las claves de las opciones deben ser únicas")
        if any(not str(v).strip() for v in normalized.values()):
            raise ValueError("Ninguna opción puede estar vacía")
        return normalized

    @model_validator(mode="after")
    def _correct_option_exists(self) -> "QuestionSeedIn":
        self.correct_option = self.correct_option.strip().upper()
        if self.correct_option not in self.options:
            raise ValueError("correct_option debe ser una de las claves de options")
        return self


class LevelSeedIn(BaseModel):
    order_index: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    learning_objectives: list[str] = Field(default_factory=list)
    passing_threshold: float = Field(default=70.0, ge=0.0, le=100.0)
    rubric_id: str | None = None
    questions: list[QuestionSeedIn] = Field(default_factory=list)


class CourseCreateIn(BaseModel):
    topic: str = Field(..., min_length=2)
    title: str = Field(..., min_length=2)
    description: str = ""
    levels: list[LevelSeedIn] = Field(..., min_length=1)

    @field_validator("levels")
    @classmethod
    def _unique_order(cls, value: list[LevelSeedIn]) -> list[LevelSeedIn]:
        orders = [lvl.order_index for lvl in value]
        if len(set(orders)) != len(orders):
            raise ValueError("order_index debe ser único dentro del curso")
        return value


class QuestionPublicOut(BaseModel):
    """Pregunta sin la clave ni la explicación: ambas se revelan solo al evaluar."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    level_id: str
    prompt: str
    options: dict[str, str]


class MaterializeCourseIn(BaseModel):
    """Materializar un curso diseñado por curriculum: solo su id; el blueprint se obtiene en el servidor."""

    model_config = ConfigDict(extra="forbid")

    course_id: str = Field(..., min_length=1, max_length=64)


class SyncRetryOut(BaseModel):
    attempted: int
    synced: int
    failed: int


class QuestionRegenOut(BaseModel):
    """Resultado de regenerar preguntas de respaldo (Ciclo 3, pendiente cerrado después del Ciclo 5)."""

    courses: int
    levels_regenerated: int
    levels_kept_attempted: int
    levels_still_template: int
    courses_now_certifiable: int


class AnswerSubmissionIn(BaseModel):
    question_id: str
    selected_option: str


class EvaluateLevelIn(BaseModel):
    level_id: str
    answers: list[AnswerSubmissionIn] = Field(..., min_length=1)


# Las respuestas públicas son los contratos de kronlearn-shared (los mismos que usan los consumidores).
CourseTreeOut = CourseTreeContract
LevelNodeOut = LevelNodeContract
EvaluateLevelOut = EvaluateLevelResultContract
QuestionResultOut = QuestionResultContract
LearningProgressSummaryOut = LearningProgressSummaryContract
