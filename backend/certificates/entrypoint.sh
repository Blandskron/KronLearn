#!/bin/bash
set -e

echo "[ENTRYPOINT] Iniciando servicio de certificados (WeasyPrint) en puerto 8008..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8008
