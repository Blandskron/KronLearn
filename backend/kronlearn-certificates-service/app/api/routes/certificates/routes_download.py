from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.certificate_service import download_certificate_pdf

router = APIRouter()


@router.get("/{code}/download")
def download_certificate_as_pdf(code: str, db: Session = Depends(get_db)):
    """Descargar el certificado como PDF (streaming)."""
    return download_certificate_pdf(db, code)
