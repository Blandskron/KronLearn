"""Esquemas Pydantic v2 para Retos Universales."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChallengeSendIn(BaseModel):
    challenged_ref: str = Field(..., min_length=1, max_length=128)
    topic: str = Field(..., min_length=2, max_length=255)
    course_id: str | None = Field(default=None, max_length=64)
    level_id: str | None = Field(default=None, max_length=64)
    message: str | None = Field(default=None, max_length=1000)


class ChallengeStatusIn(BaseModel):
    status: Literal["sent", "accepted", "rejected", "completed"]


class ChallengeScoreSubmitIn(BaseModel):
    correct_answers: int = Field(..., ge=0, le=100)
    total_questions: int = Field(..., ge=1, le=100)


class ChallengeDuelScoreOut(BaseModel):
    challenge_id: str
    status: str
    scores: dict[str, float]
    winner_handle: str | None = None


class WeeklyLeagueEntryOut(BaseModel):
    rank: int
    handle: str
    wins: int
    points: int


class ChallengeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    challenger_ref: str
    challenged_ref: str
    topic: str
    course_id: str | None = None
    level_id: str | None = None
    message: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class AvailableChallengesOut(BaseModel):
    topic: str
    courses: list[dict]
