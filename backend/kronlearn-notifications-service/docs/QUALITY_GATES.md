# Quality Gates — `kronlearn-notifications-service`

1. `POST /send` rechaza claves inválidas (`403`) y persiste notificaciones válidas (`201`).
2. `PATCH /{id}/read` y `GET /me/latest` confirman cambios en BD (`db.commit()`).
3. `/health` responde `200`.

```bash
PYTHONPATH=backend/kronlearn-notifications-service python -m pytest backend/kronlearn-notifications-service/app/tests -v
```
