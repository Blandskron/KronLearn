"""Modelos SQLAlchemy 2.0 unificados para Actividades, Progreso y Glosario."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid4())


class Activity(Base):
    """Actividad de aprendizaje agnóstica a la temática."""

    __tablename__ = "course_activities"
    __table_args__ = (Index("ix_course_activities_course_level", "course_id", "level_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    level_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    course_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    topic: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(64), nullable=False, default="practice")
    instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    content_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    extra_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserActivityProgress(Base):
    """Progreso granular del estudiante en una actividad."""

    __tablename__ = "user_activity_progress"
    __table_args__ = (UniqueConstraint("user_ref", "activity_id", name="uq_user_activity_progress"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    activity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("course_activities.id", ondelete="CASCADE"), nullable=False
    )
    progress_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    artifacts: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class GlossaryTerm(Base):
    """Término de glosario contextualizado por tema o curso."""

    __tablename__ = "glossary_terms"
    __table_args__ = (
        Index("idx_glossary_topic_term", "topic", "term"),
        UniqueConstraint("topic", "term", name="uq_glossary_topic_term"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    course_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    term: Mapped[str] = mapped_column(String(255), nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class UserFlashcardProgress(Base):
    """Progreso SM-2 de repaso espaciado por usuario y término de glosario."""

    __tablename__ = "user_flashcard_progress"
    __table_args__ = (
        UniqueConstraint("user_ref", "term_id", name="uq_user_flashcard_progress"),
        Index("ix_user_flashcard_progress_next_review", "user_ref", "next_review_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    term_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("glossary_terms.id", ondelete="CASCADE"), nullable=False
    )
    repetitions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ease_factor: Mapped[float] = mapped_column(Float, nullable=False, default=2.5)
    next_review_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )
