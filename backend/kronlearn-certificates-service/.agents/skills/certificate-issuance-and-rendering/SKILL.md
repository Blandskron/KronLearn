---
name: certificate-issuance-and-rendering
description: Cómo extender plantillas HTML/CSS, emisión, firma W3C VC y verificación de certificados en kronlearn-certificates-service.
---

# Emisión y Renderizado en `kronlearn-certificates-service`

## Procedimiento
1. Las plantillas y estilos viven en `app/templates/certificates/` (los estilos se inyectan inline y se cachean desde `app/services/html_renderer.py`).
2. Mantén la importación diferida de `weasyprint` dentro de `generate_certificate_pdf_bytes` (`app/services/pdf_generator.py`) y conserva `_safe_url_fetcher`.
3. Toda nueva tabla o columna debe registrarse en `db/models/unified_schema.py` y su migración Alembic.
4. Valida con:
   ```bash
   PYTHONPATH="backend/kronlearn-certificates-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-certificates-service/tests -v
   ```
