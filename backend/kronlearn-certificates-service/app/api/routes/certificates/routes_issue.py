from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.schemas.certificate import CertificateCreate, CertificatePublic
from app.services.certificate_service import issue_certificate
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
    user=Depends(get_current_user),
):
    """Emitir un nuevo certificado (solo guarda en BD)."""
    user_ref = _extract_user_ref(user)
    return issue_certificate(db, body, user_ref=user_ref)


@router.get("/me")
@router.get("/certificates/user/me", deprecated=True)
async def get_my_certificates(user=Depends(get_current_user), db: Session = Depends(get_db)):
    """
    📜 Retorna todos los certificados emitidos para el usuario autenticado.
    """
    user_ref = _extract_user_ref(user)

    certs = db.query(Certificate).filter(Certificate.user_ref == user_ref).all()
    return [
        {
            "certificate_code": c.certificate_code,
            "course_name": c.course_name,
            "issued_at": c.issued_at,
        }
        for c in certs
    ]
