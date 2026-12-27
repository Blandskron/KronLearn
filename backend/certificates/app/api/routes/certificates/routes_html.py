from typing import Literal
from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.certificate_service import get_certificate_html
from app.verification.rate_limiter import enforce_verify_rate_limit

router = APIRouter()


@router.get("/{code}/html", response_class=HTMLResponse)
def get_certificate_as_html(
    code: str,
    lang: Literal["es", "en"] | None = Query(default=None),
    theme: Literal["light", "dark"] = Query(default="light"),
    db: Session = Depends(get_db),
    _=Depends(enforce_verify_rate_limit),
):
    """Devuelve la representación HTML del certificado (multilingüe y tema claro/oscuro)."""
    html_str = get_certificate_html(db, code, lang=lang, theme=theme)
    return HTMLResponse(
        content=html_str,
        headers={
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:;",
            "X-Content-Type-Options": "nosniff",
        },
    )
