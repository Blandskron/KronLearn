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

## Modelos de Datos (`app/models/level.py`)
- `Course` (`courses`), `CourseLevel` (`course_levels`), `LevelQuestion` (`level_questions`)
- `UserLevelProgress` (`user_level_progress`), `UserCourseCompletion` (`user_course_completions`)
