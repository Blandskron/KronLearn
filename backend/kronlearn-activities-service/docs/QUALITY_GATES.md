# Quality Gates — `kronlearn-activities-service`

1. `/health` y `/ready` responden `200` con DB operativa.
2. Todos los endpoints de negocio rechazan peticiones sin Bearer JWT ni `X-API-KEY` (`401`).
3. Las escrituras administrativas/internas (`POST /activities/`, `/activities/batch`, `POST /glossary/`, `/glossary/batch`) rechazan JWT de estudiante sin privilegios (`403`) y aceptan `X-API-KEY` válida o JWT `admin`/`instructor`/`issuer` (`201`).
4. El upsert de progreso y de glosario es idempotente; `artifacts`/`metadata` excediendo `16 KB` o `notes > 5000` devuelven `422`.
5. `progress-summary` y `achievements` reportan explícitamente `degraded_services` ante fallos upstream y `achievements/{level}/claim` devuelve `409` si faltan puntos sin emitir certificados académicos PDF.
6. SM-2 (`GET /glossary/flashcards/due`, `POST /glossary/flashcards/{term_id}/review`) persiste estado por `(user_ref, term_id)`.

```bash
PYTHONPATH=backend/kronlearn-activities-service;backend/kronlearn-shared;db python -m pytest backend/kronlearn-activities-service/tests -v
python -m ruff check backend/kronlearn-activities-service
```
