# AGENTS.md — `kronlearn-certificates-service`

## Responsabilidad del Servicio
Emite certificados verificables (`CERT-<AÑO>-<HEX>`), renderiza vista HTML y genera PDF mediante WeasyPrint.

## Restricciones y Convenciones
- **Puerto unificado**: `8008` en `Dockerfile`, `entrypoint.sh` y `config.py`.
- **Normalización JWT**: Extraer `sub`, `user_id` o `uid` mediante `_extract_user_ref`.
- **Carga diferida de WeasyPrint**: Importar `weasyprint` dentro de `generate_certificate_pdf` para permitir pruebas unitarias sin dependencias nativas GTK.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-certificates-service python -m pytest backend/kronlearn-certificates-service/tests -v`.
