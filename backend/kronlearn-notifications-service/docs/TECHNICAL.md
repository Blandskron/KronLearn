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

## Modelos de Datos (`app/models/notification.py`)
- `Notification` (`notifications`: `id`, `user_ref`, `type`, `payload`, `is_read`, `created_at`)
