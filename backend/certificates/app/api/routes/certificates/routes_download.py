from typing import Literal
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.certificate_service import download_certificate_pdf
from app.verification.rate_limiter import enforce_verify_rate_limit

router = APIRouter()


@router.get("/{code}/download")
def download_certificate_as_pdf(
    code: str,
    lang: Literal["es", "en"] | None = Query(default=None),
    theme: Literal["light", "dark"] = Query(default="light"),
    db: Session = Depends(get_db),
    _=Depends(enforce_verify_rate_limit),
):
    """Descargar el certificado como PDF A4 horizontal (streaming)."""
    return download_certificate_pdf(db, code, lang=lang, theme=theme)
