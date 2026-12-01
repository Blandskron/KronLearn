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
