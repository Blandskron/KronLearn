from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class CertificateBase(BaseModel):
    student_name: str = Field(..., min_length=2, max_length=255)
    course_name: str = Field(..., min_length=2, max_length=255)


class CertificateCreate(CertificateBase):
    user_ref: str | None = Field(default=None, min_length=1, max_length=128)
    certificate_type: Literal["completion", "achievement", "competency", "mastery"] | None = None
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


class CertificatePublic(CertificateBase):
    id: int
    user_ref: str | None = None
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

    model_config = ConfigDict(from_attributes=True)


class CertificateRevokeRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=512)


class CertificateIntegrityResponse(BaseModel):
    certificate_code: str
    status: str
    integrity_sha256: str | None
    pdf_sha256: str | None
    snapshot_verified: bool
    signature_verified: bool
    verification_mode: str = "server_lookup_and_sha256"
