# AGENTS.md — `notifications`

## Responsabilidad del Servicio
Centraliza el envío (vía cuenta de servicio KronIAM `service.*` o `X-API-KEY`) y lectura/gestión (vía token Bearer de usuario en KronIAM) de notificaciones in-app de **KronLearn**.

## Restricciones y Convenciones
- **Contrato compartido**: el formato de envío y de lectura vive en `kronlearn_shared.contracts.notifications` (`NotificationSendContract`, `NotificationOutContract`, `NotificationsPageContract`, `NOTIFICATIONS_ENDPOINTS`, `NOTIFICATION_TYPES_BY_ISSUER`). Este servicio no define tipos ni esquemas propios.
- **Privacidad**: un payload nunca lleva el `user_ref` de otra persona (el contrato rechaza `from_user`, `actor_ref`, etc.). Los avisos guardados antes del contrato se sanean con `sanitize_notification_payload` al leerlos y al exportarlos.
- **Emisores**: `verify_service_api_key` (`verify_internal_caller`) valida cuentas de servicio KronIAM (`subject_type` `service`/`agent`, rol `service.<emisor>`) o `INTERNAL_API_KEYS` y devuelve el servicio emisor. Un emisor identificado solo envía sus tipos; una entrada sin prefijo (`unknown`) envía cualquiera por compatibilidad.
- **Idempotencia**: `(issuer, user_ref, idempotency_key)` es único. Repetir un envío devuelve el aviso existente con `200`.
- **Transacciones**: el repositorio solo hace `flush`; `NotificationService` hace `commit`/`rollback`. Ningún `GET` modifica datos (la retención vive en `db/scripts/retention_manager.py`).
- **Sin acoplamiento de dominio**: No incluir endpoints de perfilamiento ni arquetipos.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH="backend/notifications;backend/shared;db" python -m pytest backend/notifications/app/tests -v`.

## Al modificar el módulo
1. Un tipo nuevo se agrega a `NotificationTypeLiteral` y a `NOTIFICATION_TYPES_BY_ISSUER` en `kronlearn-shared` (y a `NotificationType` en `frontend/.../notifications/models.ts`), nunca en este servicio.
2. Un servicio emisor nuevo usa `kronlearn_shared.http.send_notification` con su token `client_credentials` de KronIAM (o su entrada `servicio:secreto` de `INTERNAL_API_KEYS`) y una `idempotency_key` estable por evento.
3. Un cambio de columnas va en `db/` (migración + `unified_schema.py`) y en `app/models/notification.py`.
4. Las fixtures de prueba están en `app/tests/conftest.py` (una app por sesión, BD vaciada por prueba, `database.set_engine`).

## Criterios de aceptación
1. `POST /send` responde `401` sin clave, `403` con clave inválida o tipo no permitido para el emisor, `422` fuera del contrato, `201` al crear y `200` con el mismo aviso al repetir la `idempotency_key`.
2. `GET /me` y la exportación ARCO nunca devuelven `user_ref` de terceros; `GET /me` informa `unread_count` total.
3. `PATCH /{notification_id}/read` responde `404` si el aviso no existe o es de otra persona, y marcar dos veces conserva el primer `read_at`.
4. Todo error sigue `ErrorResponse` con `trace_id`. `/metrics` cuenta los envíos por emisor, tipo y resultado sin `user_ref`.
5. Cada ruta de `NOTIFICATIONS_ENDPOINTS` existe en el servicio. `/health` responde `200`; `/ready` responde `503` si la BD falla.
