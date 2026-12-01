# AGENTS.md — `kronlearn-curriculum-service`

## Responsabilidad del Servicio
Diseña `CourseBlueprint` y `RubricSpec` personalizados a partir de `LearnerProfile`, recalibra rutas ante señales de evaluación, gestiona revisiones pedagógicas y provee ejercicios de práctica rápida (`/api/v1/training/*`).

## Restricciones y Convenciones
- **Siempre vía repositorio**: `routes/training.py` debe usar `QuickTrainingRepository` (filtrado por `active=True` y paginado).
- **Rúbricas válidas**: Toda rúbrica generada debe sumar `1.0` en los pesos de sus criterios.
- **Propagación de `user_ref` y `X-Trace-ID`**: Al aprobar niveles, propagar `user_ref` hacia `LEVELS_URL`.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-curriculum-service python -m pytest backend/kronlearn-curriculum-service/tests -v`.
