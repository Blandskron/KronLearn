# AGENTS.md — `kronlearn-challenges-service`

## Responsabilidad del Servicio
Permite a estudiantes enviarse retos sobre cualquier temática o curso y gestionar su ciclo de vida (`sent`, `accepted`, `rejected`, `completed`).

## Restricciones y Convenciones
- **Autorización estricta**: `PATCH /api/v1/challenges/{challenge_id}/status` requiere JWT y verifica que el usuario sea `challenger_ref` o `challenged_ref` (`403` para terceros).
- **Cero acceso directo a tablas ajenas**: Consulta `PROFILE_URL` y `LEVELS_URL` vía `httpx.AsyncClient`.
- **Notificaciones autenticadas**: Envía `type="challenge_received"` con `X-API-KEY` (`IA_CHALLENGES_TOKEN`).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-challenges-service python -m pytest backend/kronlearn-challenges-service/app/tests -v`.
