from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_admin_user, require_issuer_or_internal
from app.schemas.certificate import CertificateCreate, CertificatePublic, CertificateRevokeRequest
from app.services.certificate_service import issue_certificate, revoke_certificate_service
from app.models.certificate import Certificate

router = APIRouter()


def _extract_user_ref(user) -> str:
    if isinstance(user, dict):
        val = user.get("sub") or user.get("user_id") or user.get("uid")
    else:
        val = getattr(user, "sub", None) or getattr(user, "user_id", None) or getattr(user, "uid", None)
    if not val:
        raise HTTPException(status_code=401, detail="Token inválido: falta identificador de usuario")
    return str(val)


@router.post("/", response_model=CertificatePublic, status_code=201)
def issue_certificate_route(
    body: CertificateCreate,
    db: Session = Depends(get_db),
    user=Depends(require_issuer_or_internal),
):
    """Emitir un nuevo certificado (restringido a servicios internos o administradores)."""
    user_ref = _extract_user_ref(user)
    return issue_certificate(db, body, user_ref=user_ref)


@router.post("/{code}/revoke", response_model=CertificatePublic)
def revoke_certificate_route(
    code: str,
    body: CertificateRevokeRequest,
    db: Session = Depends(get_db),
    user=Depends(require_admin_user),
):
    """Revoca un certificado emitido por su código único (solo administradores)."""
    actor_ref = _extract_user_ref(user)
    return revoke_certificate_service(db, code, reason=body.reason, actor_ref=actor_ref)


@router.get("/me")
@router.get("/certificates/user/me", deprecated=True)
def get_my_certificates(user=Depends(get_current_user), db: Session = Depends(get_db)):
    """Retorna todos los certificados emitidos para el usuario autenticado."""
    user_ref = _extract_user_ref(user)

    certs = db.query(Certificate).filter(Certificate.user_ref == user_ref).all()
    return [
        {
            "id": c.id,
            "student_name": c.student_name,
            "certificate_code": c.certificate_code,
            "course_name": c.course_name,
            "issued_at": c.issued_at,
        }
        for c in certs
    ]
