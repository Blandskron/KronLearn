"""Modelos desacoplados de Retos entre Pares y Puntajes de Duelo 1v1."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid4())


class Challenge(Base):
    __tablename__ = "challenges"
    __table_args__ = (
        CheckConstraint("challenger_ref <> challenged_ref", name="ck_challenges_no_self_challenge"),
        CheckConstraint(
            "status IN ('sent', 'accepted', 'rejected', 'cancelled', 'completed')",
            name="ck_challenges_valid_status",
        ),
        Index("ix_challenges_created_at", "created_at"),
        Index("ix_challenges_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    challenger_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    challenged_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, default="Aprendizaje General")
    course_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    level_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="sent")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class ChallengeDuelScore(Base):
    __tablename__ = "challenge_duel_scores"
    __table_args__ = (
        UniqueConstraint("challenge_id", "user_ref", name="uq_challenge_duel_scores_challenge_user"),
        CheckConstraint("correct_answers >= 0 AND total_questions >= 1", name="ck_challenge_duel_scores_bounds"),
        Index("ix_challenge_duel_scores_submitted_at", "submitted_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    pseudonym_handle: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    correct_answers: Mapped[int] = mapped_column(Integer, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
