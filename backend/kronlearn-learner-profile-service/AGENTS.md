# AGENTS.md — `kronlearn-learner-profile-service`

## Responsabilidad del Servicio
Identifica qué desea aprender el estudiante (`target_topic`), su nivel previo, ritmo, edad/banda etaria y estilo cognitivo mediante escenarios diagnósticos dinámicos, emitiendo el contrato `LearnerProfile` y eventos `Outbox`.

## Restricciones y Convenciones
- **Seguridad en `/update-from-ia`**: Este endpoint es exclusivo para comunicación inter-servicio autenticada con `X-API-KEY` (`APIKeyValidator`), nunca accesible con JWT de usuario final.
- **Universalidad**: Prohibido asumir temáticas o regiones fijas (ej. LATAM o liderazgo).
- **Consistencia transaccional**: La actualización de perfil y la inserción en `outbox_events` ocurren en la misma transacción.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-learner-profile-service python -m pytest backend/kronlearn-learner-profile-service/tests -v`.
