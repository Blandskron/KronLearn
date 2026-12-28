"""Contratos de evaluation que usan otros servicios: generación de preguntas de un nivel.

learning-paths pide a evaluation las preguntas de cada nivel al materializar un curso. ``source`` dice si
las escribió un modelo (``llm``) o el respaldo determinista (``fallback``): learning-paths usa su propio banco
de plantillas en ese caso y no certifica cursos hechos solo de plantillas (decisión D4 de la auditoría).
Cada pregunta se valida (opciones distintas y no vacías, índice correcto dentro de rango) antes de usarla.
"""

from typing import Literal

from pydantic import Field, model_validator

from kronlearn_shared.contracts.base import KronLearnBaseModel

EVALUATION_CONTRACT_VERSION = "1.0.0"


class QuestionGenerationRequestContract(KronLearnBaseModel):
    topic: str = Field(..., min_length=2, max_length=255)
    level_title: str = Field(default="", max_length=255)
    learning_objectives: list[str] = Field(..., min_length=1, max_length=12)
    prior_knowledge_level: Literal["none", "beginner", "intermediate", "advanced"] = "beginner"
    language: Literal["es", "en"] = "es"
    question_count: int = Field(default=10, ge=1, le=20)


class GeneratedQuestionContract(KronLearnBaseModel):
    question: str = Field(..., min_length=5, max_length=1000)
    options: list[str] = Field(..., min_length=2, max_length=6)
    correct_index: int = Field(..., ge=0)
    explanation: str = Field(..., min_length=5, max_length=2000)

    @model_validator(mode="after")
    def _consistent(self) -> "GeneratedQuestionContract":
        cleaned = [o.strip() for o in self.options]
        if any(not o for o in cleaned) or len({o.lower() for o in cleaned}) != len(cleaned):
            raise ValueError("Las opciones deben ser distintas y no vacías")
        if self.correct_index >= len(cleaned):
            raise ValueError("correct_index fuera de rango")
        self.options = cleaned
        return self


class QuestionGenerationResultContract(KronLearnBaseModel):
    schema_version: str = EVALUATION_CONTRACT_VERSION
    topic: str
    source: Literal["llm", "fallback"]
    questions: list[GeneratedQuestionContract] = Field(default_factory=list)


EVALUATION_ENDPOINTS: dict[str, tuple[str, str]] = {
    "generate_questions": ("POST", "/api/v1/evaluation/internal/questions/generate"),
}


def evaluation_url(base_url: str, endpoint: str, **path_params: str) -> str:
    """URL absoluta de una ruta registrada; los parámetros de ruta deben venir ya codificados."""
    _, path = EVALUATION_ENDPOINTS[endpoint]
    return base_url.rstrip("/") + path.format(**path_params)
