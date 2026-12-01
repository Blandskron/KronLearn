---
name: notifications-dispatch-and-types
description: Cómo registrar nuevos tipos de eventos de notificación y validar claves de servicio en kronlearn-notifications-service.
---

# Gestión de Notificaciones en `kronlearn-notifications-service`

## Procedimiento
1. Agrega el nuevo tipo al `Literal` `NotificationType` en `app/schemas/notification.py`.
2. Si un nuevo microservicio envía notificaciones, agrega su token en `Settings` (`app/core/config.py`), `.env.example` e `ia_keys.py`.
3. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-notifications-service python -m pytest backend/kronlearn-notifications-service/app/tests -v
   ```
