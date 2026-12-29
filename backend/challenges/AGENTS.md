# AGENTS.md — `challenges`

## Responsabilidad del Servicio
Permite a estudiantes enviarse retos sobre cualquier temática o curso, gestionar su ciclo de vida (`sent`, `accepted`, `rejected`, `cancelled`, `completed`), registrar puntajes de duelos 1v1 persistidos en `challenge_duel_scores` y consultar la liga semanal anonimizada (últimos 7 días).

## Restricciones y Convenciones
- **Autorización estricta**: `PATCH /api/v1/challenges/{challenge_id}/status` y `POST /api/v1/challenges/{challenge_id}/submit-score` requieren token Bearer validado con KronIAM (RFC 7662) y validan pertenencia y rol de participante (`challenger_ref` vs `challenged_ref`).
- **Contratos compartidos**: Todos los esquemas Pydantic derivan de `kronlearn_shared.contracts.challenges`.
- **Cero acceso directo a tablas ajenas**: Consulta `PROFILE_URL`, `LEVELS_URL`, `NOTIFICATIONS_URL` y `GAMIFICATION_URL` vía `InternalServiceClient` compartido (cerrado en `lifespan`).
- **Autenticación inter-servicio**: usa la cuenta de servicio `svc-challenges` (`client_credentials`, rol `service.challenges`) con respaldo compatible a `INTERNAL_API_KEYS` para notificaciones (`challenge_received`, `challenge_status`), XP en gamificación (`points/add-internal`) y GDPR Art. 17 (`/internal/erasure/{user_ref}`).
- **Privacidad**: `PII_PSEUDONYM_SALT` es obligatorio en `ENV=prod` para `pseudonymize_ref`. OpenAPI se deshabilita automáticamente en producción.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md` y los criterios de aceptación de este documento.
2. Validar con `PYTHONPATH="backend/challenges;backend/shared;db" python -m pytest backend/challenges/app/tests -v`.

## Al modificar el módulo
1. Todo cambio de estado debe validar pertenencia (`user.user_ref in (row.challenger_ref, row.challenged_ref)`), rol específico (`challenged_ref` para `accepted`/`rejected`, `challenger_ref` para `cancelled`) y bloqueo de fila cuando corresponda.
2. Los puntajes de duelo 1v1 deben persistirse en `challenge_duel_scores` (nunca en memoria), bloqueando re-envíos (`409`) y calculando la liga semanal sobre una ventana real de 7 días con `pseudonymize_ref` (`PII_PSEUDONYM_SALT` requerido en prod).
3. Toda integración con `profile`, `levels`, `notifications` y `gamification` debe realizarse vía `InternalServiceClient` propagando `Authorization` / `X-API-KEY` (`INTERNAL_API_KEYS` con fallback a `IA_CHALLENGES_TOKEN`) y `X-Trace-ID`.
4. Cualquier cambio de esquema requiere migración Alembic en `db/alembic/versions/` y actualización de `db/models/unified_schema.py` y `kronlearn_shared.contracts.challenges`.

## Criterios de aceptación
1. `PATCH /{id}/status` rechaza peticiones sin token Bearer de KronIAM (`401`), terceros (`403`), retador intentando aceptar (`403`), retado intentando cancelar (`403`), IDs inexistentes (`404`) y transiciones inválidas (`400`).
2. `POST /send` prohíbe auto-retos (`400`), duplicados pendientes (`409`), aplica rate limiting (`429` + `Retry-After`) y envía `X-API-KEY` a `notifications`.
3. `POST /{id}/submit-score` persiste puntajes en `challenge_duel_scores`, bloquea sobrescritura (`409`), maneja empates (`is_tie=true`, `winner_handle=null`) y otorga XP best-effort a `gamification`.
4. `GET /leagues/weekly` calcula ranking anonimizado sobre ventana real de 7 días.
5. `POST /internal/erasure/{user_ref}` exige cuenta de servicio KronIAM (`service.*`) o `X-API-KEY` (`401`/`403`) y anonimiza PII en `challenges` y `challenge_duel_scores` (GDPR Art. 17).
6. `/health` responde `200`, `/ready` responde `200` (y `503` si falla DB), y `/docs` responde `404` en `ENV=prod`.
