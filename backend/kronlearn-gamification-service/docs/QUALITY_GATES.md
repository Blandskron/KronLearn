# Quality Gates — `kronlearn-gamification-service`

1. `/points/add-internal` rechaza peticiones sin `X-API-KEY` (`401`) o con clave inválida (`403`).
2. `/points/add` rechaza usuarios sin rol `admin` (`403`).
3. `/health` responde `200`.

```bash
PYTHONPATH=backend/kronlearn-gamification-service python -m pytest backend/kronlearn-gamification-service/tests -v
```
