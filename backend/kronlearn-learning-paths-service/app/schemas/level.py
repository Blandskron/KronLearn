"""Esquemas Pydantic v2 para KRONLEARN-LEVELS-SERVICE."""

from pydantic import BaseModel, ConfigDict, Field


class QuestionSeedIn(BaseModel):
    prompt: str = Field(..., min_length=1)
    options: dict[str, str] = Field(..., min_length=2)
    correct_option: str = Field(..., min_length=1, max_length=4)
    explanation: str = ""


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


class LevelNodeOut(BaseModel):
    id: str
    order_index: int
    title: str
    passing_threshold: float
    status: str
    passed: bool
    locked: bool
    score: float | None = None


class CourseTreeOut(BaseModel):
    course_id: str
    topic: str
    title: str
    completed: bool
    levels: list[LevelNodeOut]


class QuestionPublicOut(BaseModel):
    """Pregunta sin exponer correct_option al cliente."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    level_id: str
    prompt: str
    options: dict[str, str]
    hint: str = Field(default="", validation_alias="explanation")


class AnswerSubmissionIn(BaseModel):
    question_id: str
    selected_option: str


class EvaluateLevelIn(BaseModel):
    level_id: str
    answers: list[AnswerSubmissionIn] = Field(..., min_length=1)


class EvaluateLevelOut(BaseModel):
    level_id: str
    course_id: str
    score: float
    threshold: float
    passed: bool
    course_completed: bool
    feedback: str
    certificate_code: str | None = None
