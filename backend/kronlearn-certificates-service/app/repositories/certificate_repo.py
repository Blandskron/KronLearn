import json
import secrets
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.credentials.crypto import compute_credential_digest, sign_digest_hmac
from app.credentials.types import resolve_certificate_type, validate_issuance_rules
from app.models.certificate import Certificate, CertificateAuditEvent, CertificateCredential
from app.schemas.certificate import CertificateCreate


def _gen_code(prefix: str = "CERT") -> str:
    """Genera un código único criptográficamente impredecible (`CERT-YYYY-XXXXXXXXXX`)."""
    year = datetime.now(timezone.utc).year
    suffix = secrets.token_hex(6).upper()
    return f"{prefix}-{year}-{suffix}"


def record_audit_event(
    db: Session,
    certificate_code: str,
    event_type: str,
    actor_ref: str | None = None,
    detail: str | None = None,
) -> None:
    db.add(
        CertificateAuditEvent(
            certificate_code=certificate_code,
            event_type=event_type,
            actor_ref=actor_ref,
            detail=detail,
        )
    )
    db.commit()


def create_certificate(db: Session, data: CertificateCreate, user_ref: str) -> tuple[Certificate, CertificateCredential]:
    """Genera y guarda un certificado de forma idempotente con snapshot inmutable."""
    if data.idempotency_key:
        existing_cred = (
            db.query(CertificateCredential)
            .filter(CertificateCredential.idempotency_key == data.idempotency_key.strip())
            .first()
        )
        if existing_cred:
            existing_cert = db.query(Certificate).filter(Certificate.id == existing_cred.certificate_id).first()
            if existing_cert:
                return existing_cert, existing_cred

    cert_type = resolve_certificate_type(data.certificate_type, data.evaluation_score, data.rubric_id)
    validate_issuance_rules(cert_type, data.evaluation_score, data.competencies)

    for _ in range(10):
        code = _gen_code()
        issued_at = datetime.now(timezone.utc)
        cert = Certificate(
            user_ref=user_ref,
            student_name=data.student_name.strip(),
            course_name=data.course_name.strip(),
            certificate_code=code,
            issued_at=issued_at,
        )
        db.add(cert)
        try:
            db.flush()

            snapshot = {
                "certificate_code": code,
                "student_name": cert.student_name,
                "course_name": cert.course_name,
                "certificate_type": cert_type.value,
                "discipline": data.discipline,
                "difficulty_level": data.difficulty_level,
                "language": data.language,
                "course_id": data.course_id,
                "course_version": data.course_version,
                "rubric_id": data.rubric_id,
                "rubric_version": data.rubric_version,
                "evaluation_score": data.evaluation_score,
                "duration_hours": data.duration_hours,
                "competencies": data.competencies,
                "issuer_name": "KronLearn · BLANDSKRON",
                "template_version": "2.0.0",
                "issued_at": issued_at.isoformat(),
            }
            digest = compute_credential_digest(snapshot)
            cred = CertificateCredential(
                certificate_id=cert.id,
                certificate_code=code,
                idempotency_key=data.idempotency_key.strip() if data.idempotency_key else None,
                certificate_type=cert_type.value,
                discipline=data.discipline,
                difficulty_level=data.difficulty_level,
                language=data.language,
                course_id=data.course_id,
                course_version=data.course_version,
                rubric_id=data.rubric_id,
                rubric_version=data.rubric_version,
                evaluation_score=data.evaluation_score,
                duration_hours=data.duration_hours,
                competencies_json=json.dumps(data.competencies, ensure_ascii=False),
                integrity_sha256=digest,
                signature_hmac=sign_digest_hmac(digest),
                credential_snapshot_json=json.dumps(snapshot, sort_keys=True, ensure_ascii=False),
            )
            db.add(cred)
            db.add(
                CertificateAuditEvent(
                    certificate_code=code,
                    event_type="issued",
                    actor_ref=user_ref,
                    detail=f"type={cert_type.value};sha256={digest[:16]}",
                )
            )
            db.commit()
            db.refresh(cert)
            db.refresh(cred)
            return cert, cred
        except IntegrityError:
            db.rollback()
    raise RuntimeError("No se pudo generar un código único para el certificado.")


def get_by_code(db: Session, code: str) -> Certificate | None:
    return db.query(Certificate).filter(Certificate.certificate_code == code.strip()).first()


def get_credential_by_code(db: Session, code: str) -> CertificateCredential | None:
    return (
        db.query(CertificateCredential)
        .filter(CertificateCredential.certificate_code == code.strip())
        .first()
    )


def revoke_certificate(
    db: Session,
    code: str,
    reason: str,
    actor_ref: str,
) -> CertificateCredential | None:
    cert = get_by_code(db, code)
    if not cert:
        return None
    cred = get_credential_by_code(db, code)
    if not cred:
        cred = CertificateCredential(
            certificate_id=cert.id,
            certificate_code=cert.certificate_code,
        )
        db.add(cred)
    cred.status = "revoked"
    cred.revoked_at = datetime.now(timezone.utc)
    cred.revocation_reason = reason.strip()
    db.add(
        CertificateAuditEvent(
            certificate_code=cert.certificate_code,
            event_type="revoked",
            actor_ref=actor_ref,
            detail=reason.strip(),
        )
    )
    db.commit()
    db.refresh(cred)
    return cred


def update_pdf_sha256(db: Session, cred: CertificateCredential | None, pdf_sha256: str) -> None:
    if not cred:
        return
    if cred.pdf_sha256 != pdf_sha256:
        cred.pdf_sha256 = pdf_sha256
        db.add(cred)
        db.commit()


def update_verify_url(db: Session, cert: Certificate, verify_url: str) -> Certificate:
    cert.pdf_url = verify_url
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert
