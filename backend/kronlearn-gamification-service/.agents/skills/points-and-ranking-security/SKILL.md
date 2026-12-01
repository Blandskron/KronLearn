---
name: points-and-ranking-security
description: Cómo gestionar otorgamiento seguro de puntos, validación X-API-KEY y consultas de ranking en kronlearn-gamification-service.
---

# Puntos y Ranking en `kronlearn-gamification-service`

## Procedimiento
1. Todo nuevo endpoint de modificación de puntos debe validar rol `admin` o `APIKeyValidator`.
2. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-gamification-service python -m pytest backend/kronlearn-gamification-service/tests -v
   ```
