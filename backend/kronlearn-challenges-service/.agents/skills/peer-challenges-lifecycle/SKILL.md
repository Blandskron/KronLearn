---
name: peer-challenges-lifecycle
description: Cómo extender reglas de emparejamiento por temática, estados de retos y notificaciones en kronlearn-challenges-service.
---

# Ciclo de Vida de Retos en `kronlearn-challenges-service`

## Procedimiento
1. Todo cambio de estado debe validar pertenencia (`user.user_ref in (row.challenger_ref, row.challenged_ref)`).
2. Toda integración con perfil o cursos debe realizarse vía `httpx.AsyncClient` propagando `Authorization` y `X-Trace-ID`.
3. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-challenges-service python -m pytest backend/kronlearn-challenges-service/app/tests -v
   ```
