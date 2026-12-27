"""Modelos SQLAlchemy 2.0 unificados para Memoria Conversacional, Feedback y Fatiga."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid4())


class CoachingUserContext(Base):
    __tablename__ = "coaching_user_context"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False, default="Estudiante")
    current_topic: Mapped[str] = mapped_column(String(255), nullable=False, default="Aprendizaje General")
    emotional_state: Mapped[str] = mapped_column(String(32), nullable=False, default="neutral")
    key_points: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )

    turns: Mapped[list["CoachingConversationTurn"]] = relationship(
        back_populates="context", cascade="all, delete-orphan"
    )


class CoachingConversationTurn(Base):
    __tablename__ = "coaching_conversation_turns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    context_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("coaching_user_context.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    emotion: Mapped[str] = mapped_column(String(32), nullable=False, default="neutral")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    context: Mapped[CoachingUserContext] = relationship(back_populates="turns")


class CoachingInteraction(Base):
    __tablename__ = "coaching_interactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    module_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    context_type: Mapped[str] = mapped_column(String(32), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
