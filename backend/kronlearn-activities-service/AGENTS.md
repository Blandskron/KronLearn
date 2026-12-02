# AGENTS.md — `kronlearn-activities-service`

## Responsabilidad del Servicio
Gestiona actividades de aprendizaje (`course_activities`), progreso granular (`user_activity_progress`), resumen consolidado de avance, insignias de gamificación por puntaje, glosario contextual por temática (`glossary_terms`) y repaso espaciado SM-2 (`user_flashcard_progress`).

## Restricciones y Convenciones
- **Sin acceso SQL a tablas ajenas**: Toda consulta a perfil, puntos, niveles o certificados se realiza mediante `ServiceClients` (`kronlearn_shared.http.InternalServiceClient` con connection pooling y degradación explícita `degraded_services`) propagando `Authorization`, `X-API-KEY` y `X-Trace-ID`.
- **Política de certificación única**: Este servicio gestiona insignias de hitos (`achievements`), nunca emite certificados académicos PDF (exclusivos de `levels-service` tras completar ≥ 10 lecciones de ≥ 10 preguntas con aprobación de rúbrica).
- **Agnóstico al tema**: No introducir arquetipos fijos ni nombres de usuario por defecto.
- **Seguridad**: Todos los endpoints `/api/v1/*` requieren JWT RS256 (`get_current_user`); las escrituras globales o en lote (`POST /activities/`, `/activities/batch`, `POST /glossary/`, `/glossary/batch`) exigen `require_internal_or_admin` (`X-API-KEY` o JWT con rol `admin`/`instructor`/`issuer`).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md` para revisar rutas, contratos y modelos.
2. Validar cambios con `PYTHONPATH=backend/kronlearn-activities-service;backend/kronlearn-shared;db python -m pytest backend/kronlearn-activities-service/tests -v`.
3. Verificar criterios en `docs/QUALITY_GATES.md`.
