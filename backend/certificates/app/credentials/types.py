"""Tipos de certificados, reglas deterministas y formato W3C VC 2.0 / Open Badges 3.0."""

from enum import Enum
from typing import Any


class CertificateType(str, Enum):
    COMPLETION = "completion"
    ACHIEVEMENT = "achievement"
    COMPETENCY = "competency"
    MASTERY = "mastery"


class CredentialStatus(str, Enum):
    VALID = "valid"
    REVOKED = "revoked"
    EXPIRED = "expired"


def resolve_certificate_type(
    requested_type: str | None,
    evaluation_score: float | None,
    rubric_id: str | None,
) -> CertificateType:
    """Prioriza Certificate of Achievement cuando existe evaluación respaldada por rúbrica."""
    if requested_type:
        try:
            return CertificateType(requested_type.strip().lower())
        except ValueError:
            pass
    if rubric_id and evaluation_score is not None:
        return CertificateType.ACHIEVEMENT
    return CertificateType.COMPLETION


def validate_issuance_rules(
    cert_type: CertificateType,
    evaluation_score: float | None,
    competencies: list[str],
) -> None:
    """Validación determinista de reglas de negocio (la IA no puede omitir estos controles)."""
    if len(competencies) > 12:
        raise ValueError("competencies admite como máximo 12 elementos")
    for item in competencies:
        if len(item.strip()) > 120:
            raise ValueError("Cada competencia debe tener como máximo 120 caracteres")

    if cert_type in (CertificateType.ACHIEVEMENT, CertificateType.MASTERY):
        if evaluation_score is None:
            raise ValueError(f"El tipo '{cert_type.value}' requiere evaluation_score explícito")
        if evaluation_score < 0 or evaluation_score > 100:
            raise ValueError("evaluation_score debe estar entre 0 y 100")
        min_score = 85.0 if cert_type == CertificateType.MASTERY else 70.0
        if evaluation_score < min_score:
            raise ValueError(
                f"El tipo '{cert_type.value}' requiere puntaje mínimo de {min_score}% (recibido: {evaluation_score}%)"
            )


def build_w3c_vc_payload(
    *,
    certificate_code: str,
    student_name: str,
    course_name: str,
    cert_type: str,
    issuer_name: str,
    issued_at_iso: str,
    verify_url: str,
    discipline: str | None,
    difficulty_level: str | None,
    competencies: list[str],
    integrity_sha256: str | None,
    status: str,
) -> dict[str, Any]:
    """Construye un payload interoperable compatible con W3C VC 2.0 / Open Badges 3.0."""
    return {
        "@context": [
            "https://www.w3.org/ns/credentials/v2",
            "https://purl.imsglobal.org/spec/ob/v3p0/context-3.0.3.json",
        ],
        "id": verify_url,
        "type": ["VerifiableCredential", "OpenBadgeCredential"],
        "issuer": {
            "id": "urn:kronlearn:issuer:blandskron",
            "type": "Profile",
            "name": issuer_name,
        },
        "validFrom": issued_at_iso,
        "credentialStatus": {
            "id": verify_url,
            "type": "KronLearnServerStatus",
            "status": status,
        },
        "credentialSubject": {
            "type": "AchievementSubject",
            "name": student_name,
            "achievement": {
                "id": f"urn:kronlearn:credential:{certificate_code}",
                "type": "Achievement",
                "name": course_name,
                "achievementType": cert_type,
                "fieldOfStudy": discipline,
                "difficultyLevel": difficulty_level,
                "criteria": {"narrative": "Emitido mediante validación determinista en KronLearn."},
                "competencies": competencies,
            },
        },
        "integrity": {
            "algorithm": "SHA-256",
            "digest": integrity_sha256,
        },
    }
