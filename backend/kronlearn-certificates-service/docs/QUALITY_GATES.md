# Quality Gates — `kronlearn-certificates-service`

1. `/health` responde `200`.
2. `POST /certificates/` (idempotente y con validación determinista), `GET /certificates/me`, `GET /certificates/{code}`, `GET /certificates/{code}/html`, `GET /certificates/{code}/download`, `GET /certificates/{code}/integrity`, `GET /certificates/{code}/credential` y `POST /certificates/{code}/revoke` funcionan de extremo a extremo.
3. `entrypoint.sh` y `Dockerfile` usan exclusivamente puerto `8008` y WeasyPrint.
4. Pruebas unitarias, de integración y E2E en verde:

```bash
PYTHONPATH=backend/kronlearn-certificates-service python -m pytest backend/kronlearn-certificates-service/tests -v
```
