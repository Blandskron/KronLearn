import os
import tempfile
import logging
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from app.models.certificate import Certificate
from app.services.html_renderer import render_certificate_html
from app.core.config import get_settings

settings = get_settings()


def generate_certificate_pdf(cert: Certificate) -> StreamingResponse:
    """Genera un PDF a partir del HTML usando WeasyPrint con estilos profesionales."""
    from weasyprint import HTML, CSS

    html_content = render_certificate_html(cert)

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_file = os.path.join(tmpdir, f"{cert.certificate_code}.pdf")

        # Usar todos los CSS divididos
        css_files = [
            os.path.join(settings.TEMPLATE_DIR, "styles", "base.css"),
            os.path.join(settings.TEMPLATE_DIR, "styles", "layout.css"),
            os.path.join(settings.TEMPLATE_DIR, "styles", "sections.css"),
        ]

        try:
            HTML(string=html_content, base_url=settings.TEMPLATE_DIR).write_pdf(
                pdf_file,
                stylesheets=[CSS(css) for css in css_files if os.path.exists(css)]
            )
        except Exception as e:
            logging.exception("Error generando PDF")
            raise HTTPException(status_code=500, detail=f"Error generando PDF: {e}") from e

        if not os.path.exists(pdf_file):
            raise HTTPException(status_code=500, detail="PDF no se generó correctamente")

        with open(pdf_file, "rb") as f:
            pdf_bytes = f.read()

    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={cert.certificate_code}.pdf"},
    )
