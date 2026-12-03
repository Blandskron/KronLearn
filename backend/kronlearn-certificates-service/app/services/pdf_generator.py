"""Motor de generación PDF vectorial en memoria (WeasyPrint con url_fetcher anti-SSRF + fallback A4)."""

import logging
import os
from pathlib import Path
from urllib.parse import urlparse

from app.core.config import get_settings
from app.models.certificate import Certificate, CertificateCredential
from app.services.html_renderer import render_certificate_html

settings = get_settings()


def _escape_pdf_text(text: str) -> str:
    ascii_safe = text.encode("latin-1", "replace").decode("latin-1")
    return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _safe_url_fetcher(url: str, timeout: int = 10, ssl_context=None):
    """Bloquea SSRF y lecturas arbitrarias de archivos locales desde WeasyPrint."""
    from weasyprint import default_url_fetcher

    parsed = urlparse(url)
    if parsed.scheme == "data":
        return default_url_fetcher(url, timeout=timeout, ssl_context=ssl_context)
    if parsed.scheme == "file":
        allowed_root = Path(settings.TEMPLATE_DIR).resolve()
        target = Path(parsed.path).resolve()
        if str(target).startswith(str(allowed_root)):
            return default_url_fetcher(url, timeout=timeout, ssl_context=ssl_context)
    raise ValueError(f"Recurso bloqueado por política anti-SSRF de WeasyPrint: {url}")


def _build_minimal_a4_landscape_pdf(
    cert: Certificate,
    credential: CertificateCredential | None,
    lang: str,
) -> bytes:
    """Genera un PDF 1.4 A4 horizontal válido con texto seleccionable cuando GTK/WeasyPrint no está disponible."""
    issuer = credential.issuer_name if credential else "KronLearn - BLANDSKRON"
    cert_type = (credential.certificate_type if credential else "completion").upper()
    status = (credential.status if credential else "valid").upper()
    lines = [
        ("KronLearn · BLANDSKRON — VERIFIABLE ACADEMIC CREDENTIAL", 72, 520, 14),
        (f"TYPE: {cert_type} ({lang.upper()}) | STATUS: {status}", 72, 495, 10),
        (cert.student_name, 72, 420, 26),
        (cert.course_name, 72, 375, 16),
        (f"Credential ID: {cert.certificate_code}", 72, 140, 11),
        (f"Issued by: {issuer} | Date: {cert.issued_at.date().isoformat()}", 72, 120, 10),
        (f"Verify: {settings.APP_BASE_URL.rstrip('/')}/verify?code={cert.certificate_code}", 72, 100, 10),
    ]
    stream_ops = ["BT"]
    for text, x, y, size in lines:
        stream_ops.append(f"/F1 {size} Tf 1 0 0 1 {x} {y} Tm ({_escape_pdf_text(text)}) Tj")
    stream_ops.append("ET")
    stream_bytes = "\n".join(stream_ops).encode("latin-1")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 841.89 595.28] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        f"5 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("latin-1") + stream_bytes + b"\nendstream endobj\n",
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    buf.extend(f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1"))
    return bytes(buf)


def generate_certificate_pdf_bytes(
    cert: Certificate,
    credential: CertificateCredential | None = None,
    lang: str | None = None,
    theme: str = "light",
) -> bytes:
    """Renderiza el PDF vectorial A4 horizontal en memoria usando WeasyPrint (con fallback seguro sin GTK)."""
    resolved_lang = lang or (credential.language if credential else "es")
    html_content = render_certificate_html(
        cert,
        credential=credential,
        lang=resolved_lang,
        theme=theme,
    )

    try:
        from weasyprint import HTML  # Import diferido obligatorio por AGENTS.md

        pdf_bytes = HTML(
            string=html_content,
            base_url=settings.TEMPLATE_DIR,
            url_fetcher=_safe_url_fetcher,
        ).write_pdf()
        if isinstance(pdf_bytes, (bytes, bytearray)):
            return bytes(pdf_bytes)
        raise RuntimeError("WeasyPrint no retornó bytes PDF válidos")
    except (ImportError, OSError) as exc:
        logging.warning("WeasyPrint/GTK no disponible localmente (%s); usando fallback PDF A4.", exc)
        return _build_minimal_a4_landscape_pdf(cert, credential, resolved_lang)
