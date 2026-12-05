# Documentación Técnica — `kronlearn-notifications-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health` | Pública | Estado del servicio |
| `POST` | `/api/v1/notifications/send` | `X-API-KEY` | Registra notificación (`course_designed`, `evaluation_ready`, `route_adapted`, `challenge_received`, `system`, etc.) |
| `GET` | `/api/v1/notifications/me` | JWT | Lista paginada (`limit`, `offset`, `only_unread`) |
| `GET` | `/api/v1/notifications/me/latest` | JWT | Últimas 30 notificaciones (con limpieza persistida) |
| `GET` | `/api/v1/notifications/me/unread` | JWT | Últimas 20 no leídas |
| `PATCH` | `/api/v1/notifications/{id}/read` | JWT | Marca una notificación como leída |
| `POST` | `/api/v1/notifications/mark-all-read` | JWT | Marca todas como leídas |
| `GET` | `/api/v1/notifications/internal/privacy/export/{user_ref}` | `X-API-KEY` | Exportación ARCO para learner-profile: avisos recibidos (`type`, `payload`, `is_read`) |
| `DELETE` | `/api/v1/notifications/internal/privacy/erasure/{user_ref}` | `X-API-KEY` | Supresión ARCO en una transacción, idempotente: `{service, deleted: {tabla: filas}}` (`notifications`) |

Los endpoints de privacidad solo aceptan `INTERNAL_API_KEYS`; los tokens heredados `IA_*_TOKEN` (válidos para `/send`) responden `403`.

## Modelos de Datos (`app/models/notification.py`)
- `Notification` (`notifications`: `id`, `user_ref`, `type`, `payload`, `is_read`, `created_at`)
