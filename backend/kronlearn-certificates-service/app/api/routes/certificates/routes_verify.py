from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.certificate import CertificatePublic
from app.services.certificate_service import verify_certificate

router = APIRouter()


@router.get("/{code}", response_model=CertificatePublic)
def verify_certificate_route(code: str, db: Session = Depends(get_db)):
    """Verificar un certificado por código."""
    return verify_certificate(db, code)
