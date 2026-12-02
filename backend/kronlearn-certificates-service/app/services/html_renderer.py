import os
from jinja2 import Environment, FileSystemLoader, select_autoescape
from app.core.config import get_settings
from app.models.certificate import Certificate

settings = get_settings()

TEMPLATES_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "templates", "certificates"
)

# Reusar entorno Jinja para performance
_env = Environment(
    loader=FileSystemLoader(TEMPLATES_DIR),
    autoescape=select_autoescape(["html", "xml"]),
)
_template = _env.get_template("certificate_template.html")


def _get_logo_svg() -> str:
    """Carga el logo en formato SVG como texto embebido."""
    logo_path = os.path.join(settings.STATIC_DIR, "logo.svg")
    if not os.path.exists(logo_path):
        return ""
    with open(logo_path, "r", encoding="utf-8") as f:
        return f.read()


def render_certificate_html(cert: Certificate, gemini_summary: str | None = None) -> str:
    """Renderiza el HTML del certificado con Jinja2."""
    return _template.render(
        student_name=cert.student_name,
        course_name=cert.course_name,
        certificate_code=cert.certificate_code,
        issued_at=cert.issued_at,
        app_name=settings.APP_NAME,
        verify_url=f"{settings.APP_BASE_URL}/certificates/{cert.certificate_code}/html",
        logo_svg=_get_logo_svg(),  # ahora pasamos el svg embebido
        gemini_summary=gemini_summary,
    )
