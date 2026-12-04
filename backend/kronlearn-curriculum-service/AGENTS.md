# AGENTS.md — `kronlearn-curriculum-service`

## Responsabilidad del Servicio
Diseña `CourseBlueprint` y `RubricSpec` personalizados a partir de `LearnerProfile`, recalibra rutas ante señales de evaluación, gestiona revisiones pedagógicas y provee ejercicios de práctica rápida (`/api/v1/training/*`).

## Restricciones y Convenciones
- **Siempre vía repositorio**: `app/api/v1/training.py` debe usar `QuickTrainingRepository` (filtrado por `active=True`, comodines escapados y paginado). El seeding inicial se ejecuta una sola vez en `lifespan`.
- **Coherencia pedagógica y rúbricas válidas**: Todo curso generado debe pasar `validate_pedagogical_coherence` y contar con al menos `MIN_LESSONS_FOR_CERTIFICATE` (10) lecciones.
- **RBAC y propagación**: Las aprobaciones de nivel requieren roles `admin`, `instructor` o `reviewer` (`user.has_any_role`) y propagan `user_ref`, `level_id` y `X-Trace-ID` hacia `LEVELS_URL` vía `InternalServiceClient`.
- **LLM agnóstico**: Usar `get_llm_gateway()` de `kronlearn_shared.ai` con variables `LLM_*` y fallback determinista.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md` y `docs/QUALITY_GATES.md`.
2. Validar con `PYTHONPATH="backend/kronlearn-curriculum-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-curriculum-service/tests -v`.
