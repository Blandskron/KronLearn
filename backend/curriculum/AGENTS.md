# AGENTS.md — `curriculum`

## Responsabilidad del Servicio
Diseña `CourseBlueprint` y `RubricSpec` personalizados a partir de `LearnerProfile`, recalibra rutas ante señales de evaluación, gestiona revisiones pedagógicas y provee ejercicios de práctica rápida (`/api/v1/training/*`).

## Restricciones y Convenciones
- **Siempre vía repositorio**: `app/api/v1/training.py` debe usar `QuickTrainingRepository` (filtrado por `active=True`, comodines escapados y paginado). El seeding inicial se ejecuta una sola vez en `lifespan`.
- **Coherencia pedagógica y rúbricas válidas**: Todo curso generado debe pasar `validate_pedagogical_coherence` y contar con al menos `MIN_LESSONS_FOR_CERTIFICATE` (10) lecciones.
- **RBAC y propagación**: Las aprobaciones de nivel requieren roles `admin`, `instructor` o `reviewer` (`user.has_any_role`) y propagan `user_ref`, `level_id` y `X-Trace-ID` hacia `LEVELS_URL` vía `InternalServiceClient`.
- **LLM agnóstico**: Usar `get_llm_gateway()` de `kronlearn_shared.ai` con variables `LLM_*` y fallback determinista.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md` y los criterios de aceptación de este documento.
2. Validar con `PYTHONPATH="backend/curriculum;backend/shared;db" python -m pytest backend/curriculum/tests -v`.

## Al modificar el módulo
1. Todo curso generado debe retornar un `CourseBlueprint` válido (`kronlearn_shared.contracts`) y superar `validate_pedagogical_coherence` (`kronlearn_shared.orchestration`).
2. Usar `get_llm_gateway()` (`kronlearn_shared.ai`) configurado vía variables `LLM_*`. Si ningún proveedor remoto/local está disponible o la salida falla coherencia pedagógica, `_deterministic_blueprint` debe garantizar un curso completo de al menos 2 módulos y `MIN_LESSONS_FOR_CERTIFICATE` (10) niveles con rúbricas válidas.

## Criterios de aceptación
1. Los cursos generados pasan `validate_pedagogical_coherence` (módulos, mínimo `MIN_LESSONS_FOR_CERTIFICATE` = 10 niveles, actividades y pesos de rúbrica `~1.0`), con fallback determinista garantizado.
2. `recalibrate` ajusta ritmo, modalidad y objetivos según `EvaluationAndAdaptationSignal`, priorizando `remedial_content` frente a `accelerate`.
3. `PATCH /api/v1/curriculum/levels/{level_id}/approve` y CRUD de `QuickTraining` exigen RBAC (`admin`, `instructor`, `reviewer`) vía `user.has_any_role(...)`.
4. `QuickTraining` filtra siempre `active == True`, escapa comodines LIKE, soporta paginación (`limit`, `offset`) y nunca expone `correct_option` en lecturas.
5. Los endpoints internos DSAR (`/internal/privacy/*`) exigen cuenta de servicio KronIAM (`service.*`) o `X-API-KEY` y están bloqueados externamente en `nginx.conf`.
