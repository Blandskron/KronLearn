---
name: peer-challenges-lifecycle
description: Cómo extender reglas de emparejamiento por temática, estados de retos, duelos 1v1 persistidos, ligas semanales y privacidad GDPR en kronlearn-challenges-service.
---

# Ciclo de Vida de Retos en `kronlearn-challenges-service`

## Procedimiento
1. Todo cambio de estado debe validar pertenencia (`user.user_ref in (row.challenger_ref, row.challenged_ref)`), rol específico (`challenged_ref` para `accepted`/`rejected`, `challenger_ref` para `cancelled`) y bloqueo de fila cuando corresponda.
2. Los puntajes de duelo 1v1 deben persistirse en `challenge_duel_scores` (nunca en memoria), bloqueando re-envíos (`409`) y calculando la liga semanal sobre una ventana real de 7 días con `pseudonymize_ref` (`PII_PSEUDONYM_SALT` requerido en prod).
3. Toda integración con `profile`, `levels`, `notifications` y `gamification` debe realizarse vía `InternalServiceClient` propagando `Authorization` / `X-API-KEY` (`INTERNAL_API_KEYS` con fallback a `IA_CHALLENGES_TOKEN`) y `X-Trace-ID`.
4. Cualquier cambio de esquema requiere migración Alembic en `db/alembic/versions/` y actualización de `db/models/unified_schema.py` y `kronlearn_shared.contracts.challenges`.
5. Valida con:
   ```bash
   PYTHONPATH="backend/kronlearn-challenges-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-challenges-service/app/tests -v
   ```
