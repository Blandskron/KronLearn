"""Renderizador HTML seguro con Jinja2 autoescape, CSS inline cacheado, i18n y QR SVG."""

from datetime import datetime, timezone
from functools import lru_cache
import json
import os
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import get_settings
from app.credentials.i18n import format_regional_date, get_locale_strings
from app.models.certificate import Certificate, CertificateCredential
from app.renderers.qr_renderer import generate_qr_svg

settings = get_settings()

TEMPLATES_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "templates", "certificates"
)
ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")

_env = Environment(
    loader=FileSystemLoader(TEMPLATES_DIR),
    autoescape=select_autoescape(["html", "xml"]),
)
_template = _env.get_template("certificate_template.html")


@lru_cache(maxsize=8)
def _read_text_cached(path: str) -> str:
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@lru_cache(maxsize=1)
def _load_inline_css() -> str:
    styles_dir = os.path.join(TEMPLATES_DIR, "styles")
    parts = [
        _read_text_cached(os.path.join(styles_dir, name))
        for name in ("base.css", "layout.css", "sections.css")
    ]
    return "\n".join(p for p in parts if p)


def _resolve_render_status(credential: CertificateCredential | None) -> str:
    if not credential:
        return "valid"
    if credential.status in ("revoked", "redacted"):
        return credential.status
    if credential.expires_at:
        exp = credential.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            return "expired"
    return credential.status or "valid"


def render_certificate_html(
    cert: Certificate,
    gemini_summary: str | None = None,
    credential: CertificateCredential | None = None,
    lang: str | None = None,
    theme: str = "light",
) -> str:
    """Renderiza el HTML autocontenido del certificado A4 horizontal con Jinja2 y autoescape."""
    resolved_lang = (lang or (credential.language if credential else "es") or "es").lower()
    if resolved_lang not in ("es", "en"):
        resolved_lang = "es"
    resolved_theme = "dark" if theme == "dark" else "light"
    t = get_locale_strings(resolved_lang)

    cert_type = credential.certificate_type if credential else "completion"
    type_title = t.get(f"type_{cert_type}", t["type_completion"])
    lead = t.get(f"{cert_type}_lead", t["completion_lead"])
    status = _resolve_render_status(credential)
    status_label = t.get(f"status_{status}", t["status_valid"])

    competencies: list[str] = []
    if credential and credential.competencies_json:
        try:
            loaded = json.loads(credential.competencies_json)
            if isinstance(loaded, list):
                competencies = [str(item) for item in loaded if str(item).strip()]
        except Exception:
            competencies = []
    elif gemini_summary:
        competencies = [gemini_summary]

    verify_url = f"{settings.APP_BASE_URL.rstrip('/')}/verify?code={cert.certificate_code}"

    return _template.render(
        lang=resolved_lang,
        theme=resolved_theme,
        inline_css=_load_inline_css(),
        t=t,
        cert_type_title=type_title,
        achievement_lead=lead,
        status=status,
        status_label=status_label,
        student_name=cert.student_name,
        course_name=cert.course_name,
        certificate_code=cert.certificate_code,
        formatted_date=format_regional_date(cert.issued_at, resolved_lang),
        issuer_name=credential.issuer_name if credential else "KronLearn · BLANDSKRON",
        discipline=credential.discipline if credential else None,
        difficulty_level=credential.difficulty_level if credential else None,
        evaluation_score=credential.evaluation_score if credential else None,
        duration_hours=credential.duration_hours if credential else None,
        competencies=competencies,
        integrity_sha256=credential.integrity_sha256 if credential else None,
        verify_url=verify_url,
        logo_svg=_read_text_cached(os.path.join(settings.STATIC_DIR, "logo.svg")),
        seal_svg=_read_text_cached(os.path.join(ASSETS_DIR, "seal.svg")),
        qr_svg=generate_qr_svg(verify_url),
    )
