"""Esquemas Pydantic v2 para Retos Universales."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChallengeSendIn(BaseModel):
    challenged_ref: str = Field(..., min_length=1)
    topic: str = Field(..., min_length=2)
    course_id: str | None = None
    level_id: str | None = None
    message: str | None = None


class ChallengeStatusIn(BaseModel):
    status: Literal["sent", "accepted", "rejected", "completed"]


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
