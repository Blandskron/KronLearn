# Quality Gates — `kronlearn-evaluation-service`

1. Toda evaluación retorna un `EvaluationAndAdaptationSignal` válido (sin exponer `target_agent`) con `EvaluationRecord.id == signal.evaluation_id`.
2. `POST /appeal` valida existencia (`404`) y propiedad (`403`); `PATCH /appeals/{id}` exige RBAC (`admin`, `instructor`, `reviewer`).
3. `POST /peer-review` persiste en `peer_reviews`, valida existencia (`404`) y bloquea auto-revisión (`403`).
4. `POST /generate-level` produce exactamente `question_count` preguntas tanto con proveedor LLM (`LLM_*`) como en respaldo determinista.
5. `/api/v1/forum/*` requiere JWT (`401` sin credenciales), escapa comodines LIKE y protege moderación con RBAC.
6. Los endpoints DSAR (`/internal/privacy/*`) exigen `X-API-KEY` y están bloqueados externamente en `nginx.conf`.

```bash
PYTHONPATH="backend/kronlearn-evaluation-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-evaluation-service/tests -v
```
