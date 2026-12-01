# Quality Gates — `kronlearn-activities-service`

1. `/health` y `/ready` responden `200` con DB operativa.
2. Todos los endpoints de negocio rechazan peticiones sin Bearer JWT (`401`).
3. El upsert de progreso es idempotente por `(user_ref, activity_id)`.
4. La emisión de certificados usa el nombre real del perfil del usuario y propaga `X-Trace-ID`.

```bash
PYTHONPATH=backend/kronlearn-activities-service python -m pytest backend/kronlearn-activities-service/tests -v
```
