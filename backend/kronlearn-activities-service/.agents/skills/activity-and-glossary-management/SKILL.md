---
name: activity-and-glossary-management
description: Guía para extender tipos de actividades, progreso granular, logros y glosario contextual en kronlearn-activities-service.
---

# Gestión de Actividades y Glosario en `kronlearn-activities-service`

## Procedimiento
1. Nuevos tipos de actividad (`kind`) se declaran en `ActivityCreate` (`app/schemas/activity.py`).
2. Las llamadas a servicios externos deben añadirse como métodos asíncronos en `ServiceClients` (`app/services/clients.py`) propagando `X-Trace-ID`.
3. Validar siempre con:
   ```bash
   PYTHONPATH=backend/kronlearn-activities-service python -m pytest backend/kronlearn-activities-service/tests -v
   ```
