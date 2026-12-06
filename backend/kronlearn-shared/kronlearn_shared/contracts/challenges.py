"""Contratos compartidos entre microservicios y frontend para retos entre pares."""

from datetime import datetime
from typing import Literal

from pydantic import Field

from kronlearn_shared.contracts.base import KronLearnBaseModel
from kronlearn_shared.contracts.learning_paths import CourseRefContract

ChallengeStatusLiteral = Literal["sent", "accepted", "rejected", "cancelled", "completed"]
ChallengeRoleFilterLiteral = Literal["all", "sent", "received"]


class ChallengeSendContract(KronLearnBaseModel):
    """Payload canónico para enviar un reto entre pares."""

    challenged_ref: str = Field(..., min_length=1, max_length=128)
    topic: str = Field(..., min_length=2, max_length=255)
    course_id: str | None = Field(default=None, max_length=64)
    level_id: str | None = Field(default=None, max_length=64)
    message: str | None = Field(default=None, max_length=1000)


class ChallengeStatusUpdateContract(KronLearnBaseModel):
    """Payload canónico para actualizar el estado de un reto."""

    status: ChallengeStatusLiteral


class ChallengeOutContract(KronLearnBaseModel):
    """Representación pública canónica de un reto entre pares."""

    id: str
    challenger_ref: str
    challenged_ref: str
    topic: str
    course_id: str | None = None
    level_id: str | None = None
    message: str | None = None
    status: ChallengeStatusLiteral
    created_at: datetime
    updated_at: datetime


class AvailableChallengesContract(KronLearnBaseModel):
    """Contexto de tema y cursos disponibles del estudiante para proponer un reto."""

    topic: str
    courses: list[CourseRefContract] = Field(default_factory=list)


class ChallengeScoreSubmitContract(KronLearnBaseModel):
    """Payload de envío de puntaje de duelo 1v1."""

    correct_answers: int = Field(..., ge=0, le=100)
    total_questions: int = Field(..., ge=1, le=100)


class ChallengeDuelScoreContract(KronLearnBaseModel):
    """Resultado consolidado de un duelo 1v1."""

    challenge_id: str
    status: ChallengeStatusLiteral
    scores: dict[str, float]
    winner_handle: str | None = None
    is_tie: bool = False


class WeeklyLeagueEntryContract(KronLearnBaseModel):
    """Entrada anonimizada en la liga semanal (últimos 7 días).

    ``points`` es el puntaje de liga (suma de porcentajes de acierto en duelos), no XP de gamificación.
    Los empates comparten ``rank``. ``is_me`` (desde 0.4.0) marca la fila de quien consulta.
    """

    rank: int
    handle: str
    wins: int
    points: int
    is_me: bool = False
