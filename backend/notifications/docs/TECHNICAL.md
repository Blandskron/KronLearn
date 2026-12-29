# Documentación Técnica — `notifications`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Estado del servicio y de la BD (`/ready` → `503` si falla; lo usa el `HEALTHCHECK`) |
| `GET` | `/metrics` | `METRICS_TOKEN` opcional | `kronlearn_notifications_sent_total{issuer,type,outcome}` y `kronlearn_notifications_marked_read_total{mode}` (nginx no lo expone) |
| `POST` | `/api/v1/notifications/send` | KronIAM Bearer (`service.*`) o `X-API-KEY` | `NotificationSendContract`. `201` al crear; `200` con el aviso existente si se repite la `idempotency_key`; `403` si el emisor no puede enviar ese tipo; `422` fuera del contrato |
| `GET` | `/api/v1/notifications/me` | KronIAM Bearer | `NotificationsPageContract`: más recientes primero (`limit` 1–100, `offset`, `only_unread`, por defecto todas) con `unread_count` total |
| `GET` | `/api/v1/notifications/me/unread-count` | KronIAM Bearer | `{unread_count}`, consulta liviana para la campana |
| `PATCH` | `/api/v1/notifications/{notification_id}/read` | KronIAM Bearer | Marca como leída y devuelve el aviso con `read_at`. Idempotente; `404` si no existe o es de otra persona |
| `POST` | `/api/v1/notifications/mark-all-read` | KronIAM Bearer | `{updated}`: avisos que pasaron a leídos |
| `GET` | `/api/v1/notifications/internal/privacy/export/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Exportación ARCO para learner-profile: `type`, `payload` saneado, `is_read`, `created_at`, `read_at` |
| `DELETE` | `/api/v1/notifications/internal/privacy/erasure/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Supresión ARCO en una transacción, idempotente: `{service, deleted: {notifications: filas}}` |

Los endpoints internos aceptan cuentas de servicio KronIAM (`subject_type` `service`/`agent`, rol `service.*`) o respaldo `INTERNAL_API_KEYS`; los tokens humanos responden `401` y los tokens heredados `IA_*_TOKEN` responden `403`. Los errores siguen `ErrorResponse` (`error_code`, `message`, `trace_id`, `detail`). En `APP_ENV=prod` se apagan `/docs`, `/redoc` y `/openapi.json`, y el servicio exige introspección KronIAM o `INTERNAL_API_KEYS`.

## Contrato (`kronlearn_shared.contracts.notifications`, 2.0.0)
- `NotificationSendContract`: `user_ref` (1–128), `type` (`NotificationTypeLiteral`, obligatorio), `payload` e `idempotency_key` opcional (1–128).
- `NotificationPayloadContract`: `message` obligatorio (1–280, texto visible), campos propios del tipo y 4 KB como máximo. Rechaza claves con `user_ref` de terceros (`THIRD_PARTY_REF_KEYS`); a otra persona se la nombra por su handle (`pseudonymize_ref`).
- `NotificationOutContract` (con `read_at`), `NotificationsPageContract`, `NotificationUnreadCountContract` y `NotificationsMarkAllReadContract`.
- `NOTIFICATIONS_ENDPOINTS`, `notifications_url()` y `NOTIFICATION_TYPES_BY_ISSUER` (tipos permitidos por emisor). `kronlearn_shared.http.send_notification` reintenta errores transitorios solo si el aviso trae `idempotency_key`.

## Emisores
| Servicio | Tipos | `idempotency_key` | Payload |
|---|---|---|---|
| gamification | `badge_awarded`, `streak_lost` | `badge:<código>`, `streak-lost:<fecha>` | `message`, `badge_code`, `tier_level`, `tier_name` / `previous_streak` |
| learning-paths (`levels`) | `certificate_review_requested` (al autor), `certificate_review_decided` (al estudiante) | `review:<id>:requested:<fecha>`, `review:<id>:<estado>:<fecha>` | `message`, `review_id`, `course_title`, `catalog_course_id` / `course_id`, `status`, `certificate_code` |
| challenges | `challenge_received`, `challenge_status` | `challenge:<id>:received`, `challenge:<id>:<estado>` | `message`, `challenge_id`, `topic`, `status`, `challenger_handle` / `actor_handle`, `is_tie`, `winner_handle` |

Cada tipo de `NotificationTypeLiteral` tiene un único emisor. Se avisa de lo que ocurre sin que la persona esté presente o lo decide otra persona; lo que la persona acaba de hacer ya lo ve en pantalla. Los tipos retirados en 2.0.0 (`RETIRED_NOTIFICATION_TYPES`: `system`, `coaching_feedback`, `level_approved`, ...) responden `422` al enviarse y los avisos antiguos con esos tipos se siguen leyendo.

## Modelos de Datos (`app/models/notification.py`, migración `0020`)
- `Notification` (`notifications`): `id`, `user_ref` (128), `type`, `payload`, `is_read`, `created_at`, `issuer`, `idempotency_key`, `read_at`.
- Índices: `ix_notifications_user_read_created (user_ref, is_read, created_at)` y único `uq_notifications_issuer_user_idempotency (issuer, user_ref, idempotency_key)`.
- Retención (`db/scripts/retention_manager.py`): leídas a los 90 días y no leídas a los 180.
