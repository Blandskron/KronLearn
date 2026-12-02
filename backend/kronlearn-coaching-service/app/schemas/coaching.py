"""Esquemas Pydantic v2 y filtro ético (bias_guard) para COACHING."""

import re
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field

EmotionType = Literal["neutral", "motivado", "estresado", "triste", "calmado", "ansioso", "resiliente", "frustrado"]

_BIASED_PHRASES = [
    ("no sirves para", "puedes fortalecer tus habilidades en"),
    ("eres incapaz", "estás en proceso de desarrollar"),
    ("eso es obvio", "vale la pena revisar este concepto paso a paso"),
]


def apply_bias_guard(text: str) -> tuple[str, bool]:
    """Reemplaza frases potencialmente desmotivadoras o sesgadas sin importar mayúsculas."""
    flagged = False
    clean = text
    for phrase, replacement in _BIASED_PHRASES:
        pattern = re.compile(re.escape(phrase), flags=re.IGNORECASE)
        if pattern.search(clean):
            flagged = True
            clean = pattern.sub(replacement, clean)
    return clean, flagged


class ChatInitRequest(BaseModel):
    name: str | None = None
    topic: str = "Aprendizaje General"


class ChatContinueRequest(BaseModel):
    message: str = Field(..., min_length=1, validation_alias=AliasChoices("message", "text"))
    topic: str | None = None


class ChatResponse(BaseModel):
    reply: str
    emotion: EmotionType
    key_points: list[str]
    topic: str


class CoachRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    goal: str | None = None


class CoachResponse(BaseModel):
    topic: str
    message: str
    suggested_next_topics: list[str]


class FeedbackRequest(BaseModel):
    module_id: str
    topic: str = "Aprendizaje General"
    summary: str = Field(..., min_length=1)


class FeedbackResponse(BaseModel):
    module_id: str
    feedback: str
    bias_adjusted: bool


class FatigueEventRequest(BaseModel):
    minutes_active: int = Field(..., ge=1)
    error_streak: int = Field(default=0, ge=0)
    language: str = "es"


class FatigueEventResponse(BaseModel):
    suggest_break: bool
    break_seconds: int
    message: str
