from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.certificate import CertificateIntegrityResponse, CertificatePublic
from app.services.certificate_service import (
    get_w3c_credential,
    verify_certificate,
    verify_certificate_integrity,
)
from app.verification.rate_limiter import enforce_verify_rate_limit

router = APIRouter()


@router.get("/{code}/credential")
def get_certificate_credential_route(
    code: str,
    db: Session = Depends(get_db),
    _=Depends(enforce_verify_rate_limit),
):
    """Devuelve la credencial interoperable W3C VC 2.0 / Open Badges 3.0."""
    return get_w3c_credential(db, code)


@router.get("/{code}/integrity", response_model=CertificateIntegrityResponse)
def verify_certificate_integrity_route(
    code: str,
    db: Session = Depends(get_db),
    _=Depends(enforce_verify_rate_limit),
):
    """Verifica integridad SHA-256 y firma HMAC si está configurada."""
    return verify_certificate_integrity(db, code)


@router.get("/{code}", response_model=CertificatePublic)
def verify_certificate_route(
    code: str,
    db: Session = Depends(get_db),
    _=Depends(enforce_verify_rate_limit),
):
    """Verificar un certificado por código (con rate limiting anti-enumeración)."""
    return verify_certificate(db, code)
