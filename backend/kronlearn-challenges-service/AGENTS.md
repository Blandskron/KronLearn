# AGENTS.md — `kronlearn-challenges-service`

## Responsabilidad del Servicio
Permite a estudiantes enviarse retos sobre cualquier temática o curso, gestionar su ciclo de vida (`sent`, `accepted`, `rejected`, `cancelled`, `completed`), registrar puntajes de duelos 1v1 persistidos en `challenge_duel_scores` y consultar la liga semanal anonimizada (últimos 7 días).

## Restricciones y Convenciones
- **Autorización estricta**: `PATCH /api/v1/challenges/{challenge_id}/status` y `POST /api/v1/challenges/{challenge_id}/submit-score` requieren JWT RS256 y validan pertenencia y rol de participante (`challenger_ref` vs `challenged_ref`).
- **Contratos compartidos**: Todos los esquemas Pydantic derivan de `kronlearn_shared.contracts.challenges`.
- **Cero acceso directo a tablas ajenas**: Consulta `PROFILE_URL`, `LEVELS_URL`, `NOTIFICATIONS_URL` y `GAMIFICATION_URL` vía `InternalServiceClient` compartido (cerrado en `lifespan`).
- **Autenticación inter-servicio**: `INTERNAL_API_KEYS` tiene precedencia sobre `IA_CHALLENGES_TOKEN` para notificaciones (`challenge_received`, `challenge_status`), XP en gamificación (`points/add-internal`) y GDPR Art. 17 (`/internal/erasure/{user_ref}`).
- **Privacidad**: `PII_PSEUDONYM_SALT` es obligatorio en `ENV=prod` para `pseudonymize_ref`. OpenAPI se deshabilita automáticamente en producción.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md` y `docs/QUALITY_GATES.md`.
2. Validar con `PYTHONPATH="backend/kronlearn-challenges-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-challenges-service/app/tests -v`.
