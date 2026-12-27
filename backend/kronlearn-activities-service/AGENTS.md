# AGENTS.md — `kronlearn-activities-service`

## Responsabilidad del Servicio
Gestiona actividades de aprendizaje (`course_activities`), progreso granular (`user_activity_progress`), resumen consolidado de avance, insignias de gamificación por puntaje, glosario contextual por temática (`glossary_terms`) y repaso espaciado SM-2 (`user_flashcard_progress`).

## Restricciones y Convenciones
- **Sin acceso SQL a tablas ajenas**: Toda consulta a perfil, puntos, niveles o certificados se realiza mediante `ServiceClients` (`kronlearn_shared.http.InternalServiceClient` con connection pooling y degradación explícita `degraded_services`) propagando `Authorization`, `X-API-KEY` y `X-Trace-ID`.
- **Política de certificación única**: Este servicio gestiona insignias de hitos (`achievements`), nunca emite certificados académicos PDF (exclusivos de `levels-service` tras completar ≥ 10 lecciones de ≥ 10 preguntas con aprobación de rúbrica).
- **Agnóstico al tema**: No introducir arquetipos fijos ni nombres de usuario por defecto.
- **Seguridad**: Todos los endpoints `/api/v1/*` requieren autenticación Bearer validada por KronIAM RFC 7662 (`get_current_user`); las escrituras globales o en lote (`POST /activities/`, `/activities/batch`, `POST /glossary/`, `/glossary/batch`) exigen `require_internal_or_admin` (`X-API-KEY` o token KronIAM con rol `admin`/`instructor`/`issuer`).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md` para revisar rutas, contratos y modelos.
2. Validar cambios con `PYTHONPATH=backend/kronlearn-activities-service;backend/kronlearn-shared;db python -m pytest backend/kronlearn-activities-service/tests -v`.
3. Verificar criterios en `docs/QUALITY_GATES.md`.

## Al modificar el módulo
1. Nuevos tipos de actividad (`kind`) se declaran en `ActivityCreate` (`app/schemas/activity.py`).
2. Las llamadas a servicios externos deben añadirse como métodos asíncronos en `ServiceClients` (`app/services/clients.py`) propagando `X-Trace-ID`.

## Criterios de aceptación
1. `/health` y `/ready` responden `200` con DB operativa.
2. Todos los endpoints de negocio rechazan peticiones sin Bearer JWT ni `X-API-KEY` (`401`).
3. Las escrituras administrativas/internas (`POST /activities/`, `/activities/batch`, `POST /glossary/`, `/glossary/batch`) rechazan JWT de estudiante sin privilegios (`403`) y aceptan `X-API-KEY` válida o JWT `admin`/`instructor`/`issuer` (`201`).
4. El upsert de progreso y de glosario es idempotente; `artifacts`/`metadata` excediendo `16 KB` o `notes > 5000` devuelven `422`.
5. `progress-summary` y `achievements` reportan explícitamente `degraded_services` ante fallos upstream y `achievements/{level}/claim` devuelve `409` si faltan puntos sin emitir certificados académicos PDF.
6. SM-2 (`GET /glossary/flashcards/due`, `POST /glossary/flashcards/{term_id}/review`) persiste estado por `(user_ref, term_id)`.

```bash
PYTHONPATH=backend/kronlearn-activities-service;backend/kronlearn-shared;db python -m pytest backend/kronlearn-activities-service/tests -v
python -m ruff check backend/kronlearn-activities-service
```
