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
