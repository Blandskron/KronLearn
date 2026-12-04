"""Modelos SQLAlchemy 2.0 para Evaluaciones (Motor de Evaluación) y Debates Comunitarios."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid4())


class EvaluationRecord(Base):
    """Registro persistente de evaluaciones basadas en rúbricas dinámicas."""

    __tablename__ = "evaluations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    module_id: Mapped[str] = mapped_column(String(64), nullable=False)
    level_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rubric_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    objective_met: Mapped[bool] = mapped_column(Boolean, nullable=False)
    signal_payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class DebatePromptRecord(Base):
    """Pregunta/debate diario agnóstico a la temática."""

    __tablename__ = "debate_prompts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    topic: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    answers: Mapped[list["DebateAnswerRecord"]] = relationship(
        back_populates="prompt", cascade="all, delete-orphan"
    )


class DebateAnswerRecord(Base):
    """Respuesta de un estudiante en un debate comunitario (sin FK ni SQL cross-DB)."""

    __tablename__ = "debate_answers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    prompt_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("debate_prompts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    author_name: Mapped[str] = mapped_column(String(128), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    prompt: Mapped[DebatePromptRecord] = relationship(back_populates="answers")


class EvaluationAppealRecord(Base):
    """Registro persistente de solicitudes de revisión humana (GDPR Art. 22)."""

    __tablename__ = "evaluation_appeals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    evaluation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="queued_for_human_review", nullable=False)
    reviewer_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class PeerReviewRecord(Base):
    """Registro persistente de revisiones entre pares guiadas por rúbrica."""

    __tablename__ = "peer_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    evaluation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    reviewer_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    clarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    depth_score: Mapped[float] = mapped_column(Float, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    feedback: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
