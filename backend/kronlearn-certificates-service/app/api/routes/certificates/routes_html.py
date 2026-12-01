from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.certificate_service import get_certificate_html

router = APIRouter()


@router.get("/{code}/html", response_class=HTMLResponse)
def get_certificate_as_html(code: str, db: Session = Depends(get_db)):
    """Ver certificado como HTML renderizado (para visualización en web)."""
    return get_certificate_html(db, code)
