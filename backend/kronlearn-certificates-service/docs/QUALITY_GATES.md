# Quality Gates — `kronlearn-certificates-service`

1. `/health` responde `200`.
2. `POST /certificates/` + `GET /certificates/me` + `GET /certificates/{code}` funcionan de extremo a extremo.
3. `entrypoint.sh` y `Dockerfile` usan exclusivamente puerto `8008` y WeasyPrint.

```bash
PYTHONPATH=backend/kronlearn-certificates-service python -m pytest backend/kronlearn-certificates-service/tests -v
```
