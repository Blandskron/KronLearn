# Quality Gates — `kronlearn-challenges-service`

1. `PATCH /{id}/status` rechaza peticiones sin JWT (`401`) y de usuarios no participantes (`403`).
2. `POST /send` prohíbe auto-retos (`400`) y envía `X-API-KEY` a `notifications`.
3. `/health` y `/ready` responden `200`.

```bash
PYTHONPATH=backend/kronlearn-challenges-service python -m pytest backend/kronlearn-challenges-service/app/tests -v
```
