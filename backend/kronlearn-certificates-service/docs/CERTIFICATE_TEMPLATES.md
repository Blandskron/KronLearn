# Plantillas de Certificados (`CERTIFICATE_TEMPLATES.md`)

- **Plantilla principal**: `app/templates/certificates/certificate_template.html` (versión `2.0.0`).
- **Estilos modulares**: `styles/base.css`, `styles/layout.css`, `styles/sections.css`.
- **Idiomas soportados**: Español (`es`) e Inglés (`en`) mediante `app/credentials/i18n.py` sin duplicar plantillas.
- **Tipos de certificado**:
  1. `completion`: Certificate of Completion.
  2. `achievement`: Certificate of Achievement (priorizado cuando existe evaluación respaldada por rúbrica).
  3. `competency`: Certificate of Competency.
  4. `mastery`: Certificate of Mastery (`evaluation_score >= 85`).
- **Seguridad**: Jinja2 con `select_autoescape(["html", "xml"])`; no se permite HTML arbitrario generado por IA ni recursos remotos.
