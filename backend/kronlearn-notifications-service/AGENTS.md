# AGENTS.md — `kronlearn-notifications-service`

## Responsabilidad del Servicio
Centraliza el envío (vía `X-API-KEY`) y lectura/gestión (vía JWT) de notificaciones in-app de **KronLearn**.

## Restricciones y Convenciones
- **Validación `X-API-KEY`**: `verify_service_api_key` usa `APIKeyValidator` de `kronlearn_shared`.
- **Persistencia explícita**: Toda mutación (incluyendo limpieza de notificaciones leídas antiguas en `/me/latest`) debe confirmarse con `db.commit()`.
- **Sin acoplamiento de dominio**: No incluir endpoints de perfilamiento ni arquetipos.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-notifications-service python -m pytest backend/kronlearn-notifications-service/app/tests -v`.

## Al modificar el módulo
1. Agrega el nuevo tipo al `Literal` `NotificationType` en `app/schemas/notification.py`.
2. Si un nuevo microservicio envía notificaciones, agrega su token en `Settings` (`app/core/config.py`), `.env.example` e `ia_keys.py`.

## Criterios de aceptación
1. `POST /send` rechaza claves inválidas (`403`) y persiste notificaciones válidas (`201`).
2. `PATCH /{id}/read` y `GET /me/latest` confirman cambios en BD (`db.commit()`).
3. `/health` responde `200`.
