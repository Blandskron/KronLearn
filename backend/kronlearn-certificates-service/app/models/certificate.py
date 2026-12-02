from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Certificate(Base):
    """Tabla principal `certificates` (100% compatible con db/models/unified_schema.py)."""

    __tablename__ = "certificates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    student_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    course_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    certificate_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    pdf_url: Mapped[str | None] = mapped_column(String(512), nullable=True)


class CertificateCredential(Base):
    """Metadatos académicos inmutables, integridad SHA-256, idempotencia y revocación."""

    __tablename__ = "certificate_credentials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    certificate_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("certificates.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    certificate_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True, index=True)

    certificate_type: Mapped[str] = mapped_column(String(32), default="completion", nullable=False)
    discipline: Mapped[str | None] = mapped_column(String(128), nullable=True)
    difficulty_level: Mapped[str | None] = mapped_column(String(64), nullable=True)
    language: Mapped[str] = mapped_column(String(8), default="es", nullable=False)
    course_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    course_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    rubric_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rubric_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    evaluation_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    competencies_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)

    issuer_name: Mapped[str] = mapped_column(String(128), default="KronLearn · BLANDSKRON", nullable=False)
    template_version: Mapped[str] = mapped_column(String(32), default="2.0.0", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="valid", nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[str | None] = mapped_column(String(512), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    integrity_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    pdf_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    signature_hmac: Mapped[str | None] = mapped_column(String(128), nullable=True)
    credential_snapshot_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class CertificateAuditEvent(Base):
    """Trazabilidad de emisión, descarga, verificación y revocación."""

    __tablename__ = "certificate_audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    certificate_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    actor_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    detail: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
