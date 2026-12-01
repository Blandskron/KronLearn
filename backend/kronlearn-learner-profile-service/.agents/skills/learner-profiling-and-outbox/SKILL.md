---
name: learner-profiling-and-outbox
description: Cómo evolucionar escenarios diagnósticos universales, inferencia cognitiva y eventos Outbox en kronlearn-learner-profile-service.
---

# Perfilamiento Universal y Outbox en `kronlearn-learner-profile-service`

## Procedimiento
1. Todo nuevo atributo del perfil debe reflejarse en `LearnerProfile` (`kronlearn_shared.contracts`).
2. Toda actualización de estado que deba notificar al motor curricular debe persistir un evento en `OutboxEventRecord` mediante `ProfileRepository.update_profile_and_emit_outbox`.
3. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-learner-profile-service python -m pytest backend/kronlearn-learner-profile-service/tests -v
   ```
