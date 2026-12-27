"""Contratos compartidos de certificados verificables entre microservicios KronLearn."""

from datetime import datetime
from typing import Literal

from pydantic import ConfigDict, Field

from kronlearn_shared.contracts.base import KronLearnBaseModel

CertificateTypeLiteral = Literal["completion", "achievement", "competency", "mastery"]
CertificateStatusLiteral = Literal["valid", "revoked", "expired", "redacted"]


class CertificateCreateContract(KronLearnBaseModel):
    """Payload canónico para emisión inter-servicio de certificados."""

    user_ref: str | None = Field(default=None, min_length=1, max_length=128)
    student_name: str = Field(..., min_length=2, max_length=255)
    course_name: str = Field(..., min_length=2, max_length=255)
    certificate_type: CertificateTypeLiteral | None = None
    discipline: str | None = Field(default=None, max_length=128)
    difficulty_level: str | None = Field(default=None, max_length=64)
    language: Literal["es", "en"] = "es"
    course_id: str | None = Field(default=None, max_length=64)
    course_version: str | None = Field(default=None, max_length=32)
    rubric_id: str | None = Field(default=None, max_length=64)
    rubric_version: str | None = Field(default=None, max_length=32)
    evaluation_score: float | None = Field(default=None, ge=0, le=100)
    duration_hours: float | None = Field(default=None, gt=0)
    competencies: list[str] = Field(default_factory=list, max_length=12)
    idempotency_key: str | None = Field(default=None, max_length=128)


class CertificatePublicContract(KronLearnBaseModel):
    """Representación pública canónica de un certificado verificable."""

    id: int
    user_ref: str | None = None
    student_name: str
    course_name: str
    certificate_code: str
    issued_at: datetime
    pdf_url: str | None = None
    valid: bool = True
    status: str = "valid"
    certificate_type: str = "completion"
    issuer_name: str = "KronLearn · BLANDSKRON"
    discipline: str | None = None
    difficulty_level: str | None = None
    language: str = "es"
    course_id: str | None = None
    template_version: str = "2.0.0"
    integrity_sha256: str | None = None
    revoked_at: datetime | None = None
    revocation_reason: str | None = None

    model_config = ConfigDict(from_attributes=True, extra="ignore")
