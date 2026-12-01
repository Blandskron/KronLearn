---
name: certificate-issuance-and-rendering
description: Cómo extender plantillas HTML/CSS, emisión y verificación de certificados en kronlearn-certificates-service.
---

# Emisión y Renderizado en `kronlearn-certificates-service`

## Procedimiento
1. Las plantillas y estilos viven en `app/templates/certificates/`.
2. Mantén la importación de `weasyprint` dentro de `generate_certificate_pdf` (`app/services/pdf_generator.py`).
3. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-certificates-service python -m pytest backend/kronlearn-certificates-service/tests -v
   ```
