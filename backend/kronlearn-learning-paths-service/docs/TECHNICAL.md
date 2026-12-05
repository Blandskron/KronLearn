# Documentación Técnica — `kronlearn-learning-paths-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad |
| `POST` | `/api/v1/levels/courses` | JWT | Crea curso y niveles con preguntas |
| `POST` | `/api/v1/levels/courses/materialize` | JWT | Materializa un `CourseBlueprint` |
| `GET` | `/api/v1/levels/me` | JWT | Árbol de cursos y estado de desbloqueo por curso |
| `GET` | `/api/v1/levels/{level_id}/questions` | JWT | Preguntas públicas (sin `correct_option`) |
| `POST` | `/api/v1/levels/evaluate` | JWT | Evalúa respuestas en servidor, otorga puntos y emite certificado |
| `POST` | `/api/v1/levels/{user_ref}/generate-next` | `X-API-KEY` | Trigger interno tras aprobación curricular |
| `GET` | `/api/v1/levels/internal/privacy/export/{user_ref}` | `X-API-KEY` | Exportación ARCO para learner-profile: cursos personalizados, progreso por nivel y cursos completados (con código de certificado) |
| `DELETE` | `/api/v1/levels/internal/privacy/erasure/{user_ref}` | `X-API-KEY` | Supresión ARCO en una transacción, idempotente: `{service, deleted: {tabla: filas}}` (cursos personalizados con sus niveles y preguntas, progreso por nivel y cursos completados; los cursos de catálogo (`is_catalog_seed`) no se borran) |

Al borrar un curso personalizado, PostgreSQL elimina en cascada lo que cuelga de él en otros servicios (módulos, actividades y glosario del curso, y el progreso sobre ellos). Los endpoints de privacidad solo aceptan `INTERNAL_API_KEYS`.

## Modelos de Datos (`app/models/level.py`)
- `Course` (`courses`), `CourseLevel` (`course_levels`), `LevelQuestion` (`level_questions`)
- `UserLevelProgress` (`user_level_progress`), `UserCourseCompletion` (`user_course_completions`)
