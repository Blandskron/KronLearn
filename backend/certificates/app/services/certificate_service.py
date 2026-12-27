# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

import json
from datetime import datetime, timezone
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.credentials.crypto import (
    compute_credential_digest,
    compute_sha256_bytes,
    sign_vc_proof,
    verify_digest_hmac,
)
from app.credentials.types import build_w3c_vc_payload
from app.models.certificate import Certificate, CertificateCredential
from app.repositories.certificate_repo import (
    create_certificate,
    get_cert_with_credential,
    redact_user_certificates,
    revoke_certificate,
)
from app.schemas.certificate import (
    CertificateCreate,
    CertificateIntegrityResponse,
    CertificatePublic,
)
from app.services.html_renderer import render_certificate_html
from app.services.pdf_generator import generate_certificate_pdf_bytes

settings = get_settings()


def _resolve_status(cred: CertificateCredential | None) -> str:
    if not cred:
        return "valid"
    if cred.status in ("revoked", "redacted"):
        return cred.status
    if cred.expires_at:
        exp = cred.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            return "expired"
    return cred.status or "valid"


def to_public_dto(cert: Certificate, cred: CertificateCredential | None) -> CertificatePublic:
    status = _resolve_status(cred)
    return CertificatePublic(
        id=cert.id,
        user_ref=cert.user_ref,
        student_name=cert.student_name,
        course_name=cert.course_name,
        certificate_code=cert.certificate_code,
        issued_at=cert.issued_at,
        pdf_url=cert.pdf_url or f"/certificates/{cert.certificate_code}/download",
        valid=(status == "valid"),
        status=status,
        certificate_type=cred.certificate_type if cred else "completion",
        issuer_name=cred.issuer_name if cred else "KronLearn · BLANDSKRON",
        discipline=cred.discipline if cred else None,
        difficulty_level=cred.difficulty_level if cred else None,
        language=cred.language if cred else "es",
        course_id=cred.course_id if cred else None,
        template_version=cred.template_version if cred else "2.0.0",
        integrity_sha256=cred.integrity_sha256 if cred else None,
        revoked_at=cred.revoked_at if cred else None,
        revocation_reason=cred.revocation_reason if cred else None,
    )


def issue_certificate(
    db: Session,
    payload: CertificateCreate,
    user_ref: str,
    actor_ref: str | None = None,
) -> tuple[CertificatePublic, bool]:
    """Crea un certificado de forma idempotente tras validación determinista."""
    try:
        cert, cred, created = create_certificate(db, payload, user_ref=user_ref, actor_ref=actor_ref)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return to_public_dto(cert, cred), created


def list_user_certificates(
    db: Session,
    user_ref: str,
    limit: int = 50,
    offset: int = 0,
) -> list[CertificatePublic]:
    """Lista los certificados del usuario ordenados del más reciente al más antiguo."""
    rows = (
        db.query(Certificate, CertificateCredential)
        .outerjoin(CertificateCredential, CertificateCredential.certificate_id == Certificate.id)
        .filter(Certificate.user_ref == user_ref)
        .order_by(Certificate.issued_at.desc(), Certificate.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [to_public_dto(cert, cred) for cert, cred in rows]


def get_certificate_html(
    db: Session,
    code: str,
    lang: str | None = None,
    theme: str = "light",
) -> str:
    """Devuelve el HTML renderizado de un certificado."""
    cert, cred = get_cert_with_credential(db, code)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    return render_certificate_html(cert, credential=cred, lang=lang, theme=theme)


def verify_certificate(db: Session, code: str) -> CertificatePublic:
    """Verifica existencia y estado de validez/revocación del certificado."""
    cert, cred = get_cert_with_credential(db, code)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    return to_public_dto(cert, cred)


def revoke_certificate_service(db: Session, code: str, reason: str, actor_ref: str) -> CertificatePublic:
    """Revoca un certificado emitido dejando trazabilidad (409 si ya fue revocado)."""
    cert, cred, already_revoked = revoke_certificate(db, code, reason=reason, actor_ref=actor_ref)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    if already_revoked:
        raise HTTPException(status_code=409, detail="El certificado ya se encuentra revocado")
    return to_public_dto(cert, cred)


def erase_user_certificates_service(db: Session, user_ref: str) -> dict:
    """Ejecuta anonimización GDPR Art. 17 sobre certificados del usuario."""
    count = redact_user_certificates(db, user_ref=user_ref)
    return {"status": "redacted", "certificates_redacted": count}


def get_w3c_credential(db: Session, code: str) -> dict:
    """Devuelve la credencial interoperable W3C VC 2.0 / Open Badges 3.0."""
    cert, cred = get_cert_with_credential(db, code)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    competencies: list[str] = []
    if cred and cred.competencies_json:
        try:
            competencies = json.loads(cred.competencies_json)
        except Exception:
            competencies = []
    verify_url = f"{settings.APP_BASE_URL.rstrip('/')}/verify?code={cert.certificate_code}"
    payload = build_w3c_vc_payload(
        certificate_code=cert.certificate_code,
        student_name=cert.student_name,
        course_name=cert.course_name,
        cert_type=cred.certificate_type if cred else "completion",
        issuer_name=cred.issuer_name if cred else "KronLearn · BLANDSKRON",
        issued_at_iso=cert.issued_at.isoformat(),
        verify_url=verify_url,
        discipline=cred.discipline if cred else None,
        difficulty_level=cred.difficulty_level if cred else None,
        competencies=competencies,
        integrity_sha256=cred.integrity_sha256 if cred else None,
        status=_resolve_status(cred),
    )
    proof = sign_vc_proof(cred.integrity_sha256 if cred else None, settings.APP_BASE_URL)
    if proof:
        payload["proof"] = proof
    return payload


def verify_certificate_integrity(db: Session, code: str) -> CertificateIntegrityResponse:
    """Comprueba integridad SHA-256 del snapshot inmutable y firma HMAC si aplica."""
    cert, cred = get_cert_with_credential(db, code)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    status = _resolve_status(cred)
    snapshot_verified = False
    signature_verified = False
    if cred and cred.credential_snapshot_json and cred.integrity_sha256:
        try:
            snapshot = json.loads(cred.credential_snapshot_json)
            recomputed = compute_credential_digest(snapshot)
            snapshot_verified = recomputed == cred.integrity_sha256
            signature_verified = verify_digest_hmac(cred.integrity_sha256, cred.signature_hmac)
        except Exception:
            snapshot_verified = False
    return CertificateIntegrityResponse(
        certificate_code=cert.certificate_code,
        status=status,
        integrity_sha256=cred.integrity_sha256 if cred else None,
        pdf_sha256=cred.pdf_sha256 if cred else None,
        snapshot_verified=snapshot_verified,
        signature_verified=signature_verified,
    )


def download_certificate_pdf(
    db: Session,
    code: str,
    lang: str | None = None,
    theme: str = "light",
) -> StreamingResponse:
    """Genera el PDF A4 horizontal de forma segura y sin efectos secundarios en DB."""
    cert, cred = get_cert_with_credential(db, code)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificado no encontrado")
    pdf_bytes = generate_certificate_pdf_bytes(cert, credential=cred, lang=lang, theme=theme)
    pdf_digest = compute_sha256_bytes(pdf_bytes)
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={cert.certificate_code}.pdf",
            "X-Credential-SHA256": pdf_digest,
            "Cache-Control": "private, max-age=300",
        },
    )
