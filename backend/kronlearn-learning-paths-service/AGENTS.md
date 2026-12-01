# AGENTS.md — `kronlearn-learning-paths-service`

## Responsabilidad del Servicio
Materializa `CourseBlueprint`s en cursos y niveles persistentes, calcula el desbloqueo secuencial **por curso** y evalúa respuestas en servidor contra la clave almacenada en BD.

## Restricciones y Convenciones
- **Desbloqueo por curso**: El nivel 1 de **cada** curso inicia desbloqueado (`locked=False`); nunca calcular el bloqueo globalmente entre cursos.
- **Validación en servidor**: Nunca aceptar `correct_option` desde el cliente ni exponerla en `GET /levels/{level_id}/questions`.
- **Completitud sin duplicados**: Usar `get_or_create_course_completion` (`uq_user_course_completion`).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-learning-paths-service python -m pytest backend/kronlearn-learning-paths-service/tests -v`.
