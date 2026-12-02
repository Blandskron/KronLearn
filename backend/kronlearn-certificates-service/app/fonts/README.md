# Tipografías del Sistema de Certificados KronLearn

Las plantillas utilizan la familia tipográfica oficial del ecosistema:
- **Plus Jakarta Sans** (OFL-1.1): identidad institucional y títulos modernos.
- **Source Serif 4** (OFL-1.1): títulos académicos y nombre del estudiante.
- **Inter** (OFL-1.1): metadatos y texto complementario.
- **JetBrains Mono** (OFL-1.1): identificadores de credencial y huellas SHA-256.

En entornos Docker/Linux, las fuentes locales `.ttf`/`.woff2` pueden montarse o copiarse en `app/fonts/` sin depender de CDN externos; en caso de no estar presentes en el contenedor base, las hojas de estilo incluyen fallbacks Unicode compatibles (`DejaVu Sans`, `DejaVu Serif`, `DejaVu Sans Mono`).
