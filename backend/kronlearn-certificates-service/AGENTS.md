# AGENTS.md — `kronlearn-certificates-service`

## Responsabilidad del Servicio
Emite certificados verificables (`CERT-<AÑO>-<12HEX>`), expone credenciales W3C VC 2.0 / Open Badges 3.0 con firma Ed25519 opcional, renderiza vista HTML autocontenida y genera PDF A4 horizontal mediante WeasyPrint.

## Restricciones y Convenciones
- **Puerto unificado**: `8008` en `Dockerfile` y `docker-compose.yml`.
- **Contratos compartidos**: Mantener sincronizados `db/models/unified_schema.py` (migraciones Alembic) y `kronlearn_shared.contracts.certificates`.
- **Carga diferida de WeasyPrint**: Importar `weasyprint` dentro de `generate_certificate_pdf_bytes` (`app/services/pdf_generator.py`) con `_safe_url_fetcher` anti-SSRF.
- **GDPR Art. 17**: Pseudonimizar `actor_ref` en auditoría y soportar anonimización vía `/internal/erasure/{user_ref}`.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH="backend/kronlearn-certificates-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-certificates-service/tests -v`.

## Al modificar el módulo
1. Las plantillas y estilos viven en `app/templates/certificates/` (los estilos se inyectan inline y se cachean desde `app/services/html_renderer.py`).
2. Mantén la importación diferida de `weasyprint` dentro de `generate_certificate_pdf_bytes` (`app/services/pdf_generator.py`) y conserva `_safe_url_fetcher`.
3. Toda nueva tabla o columna debe registrarse en `db/models/unified_schema.py` y su migración Alembic.

## Criterios de aceptación
1. `/health` y `/ready` responden `200`; `/.well-known/jwks.json` expone JWKS válido.
2. `POST /api/v1/certificates/` (y alias `/certificates/`), `GET .../me`, `GET .../{code}`, `GET .../{code}/html` (CSS inline + CSP), `GET .../{code}/download` (sin side effects DB), `GET .../{code}/integrity`, `GET .../{code}/credential` (W3C VC 2.0 + `proof` Ed25519), `POST .../{code}/revoke` (`409` en re-revocación) y `POST .../internal/erasure/{user_ref}` pasan de extremo a extremo.
3. `Dockerfile` usa puerto `8008`, licencia MIT y `HEALTHCHECK` verificado contra `/ready`.
4. Pruebas unitarias y de integración en verde (0 `DeprecationWarning` de FastAPI) con el comando de Protocolo de Trabajo.
