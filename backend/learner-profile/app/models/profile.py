"""Modelos SQLAlchemy 2.0 unificados para Perfilamiento Universal (Motor de Perfilamiento) y Outbox."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid4())


class LearnerProfileRecord(Base):
    __tablename__ = "learner_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country: Mapped[str | None] = mapped_column(String(64), nullable=True)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_band: Mapped[str] = mapped_column(String(32), nullable=False, default="unspecified")
    target_topic: Mapped[str] = mapped_column(String(255), nullable=False)
    prior_knowledge_level: Mapped[str] = mapped_column(String(32), nullable=False, default="beginner")
    pace: Mapped[str] = mapped_column(String(32), nullable=False, default="moderate")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="es")
    # draft: perfil creado, diagnóstico pendiente; diagnosed: diagnóstico respondido (migración 0015).
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft", server_default="draft")
    profile_payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )

    scenarios: Mapped[list["DiagnosticScenarioRecord"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )


class DiagnosticScenarioRecord(Base):
    __tablename__ = "diagnostic_scenarios"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("learner_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    option_a: Mapped[str] = mapped_column(Text, nullable=False)
    option_b: Mapped[str] = mapped_column(Text, nullable=False)
    option_c: Mapped[str] = mapped_column(Text, nullable=False)
    selected_option: Mapped[str | None] = mapped_column(String(4), nullable=True)

    profile: Mapped[LearnerProfileRecord] = relationship(back_populates="scenarios")


class OutboxEventRecord(Base):
    __tablename__ = "outbox_events"
    __table_args__ = (Index("idx_profile_outbox_pending", "status", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    event_type: Mapped[str] = mapped_column(String(128), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(128), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class ConsentRecord(Base):
    """Registro de consentimiento granular (ISO/IEC TS 27560:2023)."""

    __tablename__ = "consent_records"
    __table_args__ = (Index("idx_consent_user_purpose", "user_ref", "purpose", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    legal_basis: Mapped[str] = mapped_column(String(64), nullable=False, default="consent")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="granted")
    evidence_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DSARRequestRecord(Base):
    """Registro auditable de solicitudes ARCO/ARCOP."""

    __tablename__ = "dsar_requests"
    __table_args__ = (Index("idx_dsar_user_type", "user_ref", "request_type", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    request_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PrivacyAuditLogRecord(Base):
    """Auditoría de privacidad sin PII en claro: el actor se guarda seudonimizado (migración 0006)."""

    __tablename__ = "privacy_audit_logs"
    __table_args__ = (Index("idx_privacy_audit_action", "action", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    actor_ref_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
