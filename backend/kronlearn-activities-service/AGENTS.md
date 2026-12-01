# AGENTS.md — `kronlearn-activities-service`

## Responsabilidad del Servicio
Gestiona actividades de aprendizaje (`course_activities`), progreso granular (`user_activity_progress`), logros por puntaje, emisión de certificados de hitos y el glosario contextual por temática (`glossary_terms`).

## Restricciones y Convenciones
- **Sin acceso SQL a tablas ajenas**: Toda consulta a perfil, puntos, niveles o certificados se realiza mediante `ServiceClients` (`httpx.AsyncClient`) propagando `Authorization` y `X-Trace-ID`.
- **Agnóstico al tema**: No introducir arquetipos fijos ni nombres de usuario por defecto.
- **Seguridad**: Todos los endpoints `/api/v1/*` requieren JWT RS256 (`get_current_user`).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md` para revisar rutas y modelos.
2. Validar cambios con `PYTHONPATH=backend/kronlearn-activities-service python -m pytest backend/kronlearn-activities-service/tests -v`.
3. Verificar criterios en `docs/QUALITY_GATES.md`.
