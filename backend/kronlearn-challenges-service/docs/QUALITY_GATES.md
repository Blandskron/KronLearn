# Quality Gates — `kronlearn-challenges-service`

1. `PATCH /{id}/status` rechaza peticiones sin JWT (`401`), terceros (`403`), retador intentando aceptar (`403`), retado intentando cancelar (`403`), IDs inexistentes (`404`) y transiciones inválidas (`400`).
2. `POST /send` prohíbe auto-retos (`400`), duplicados pendientes (`409`), aplica rate limiting (`429` + `Retry-After`) y envía `X-API-KEY` a `notifications`.
3. `POST /{id}/submit-score` persiste puntajes en `challenge_duel_scores`, bloquea sobrescritura (`409`), maneja empates (`is_tie=true`, `winner_handle=null`) y otorga XP best-effort a `gamification`.
4. `GET /leagues/weekly` calcula ranking anonimizado sobre ventana real de 7 días.
5. `POST /internal/erasure/{user_ref}` exige `X-API-KEY` (`401`/`403`) y anonimiza PII en `challenges` y `challenge_duel_scores` (GDPR Art. 17).
6. `/health` responde `200`, `/ready` responde `200` (y `503` si falla DB), y `/docs` responde `404` en `ENV=prod`.

```bash
PYTHONPATH="backend/kronlearn-challenges-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-challenges-service/app/tests -v
```
