# Documentación Técnica — `kronlearn-curriculum-service`

## Endpoints

| Método | Ruta | Auth / RBAC | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad y verificación de BD (`SELECT 1`) |
| `POST` | `/api/v1/curriculum/courses/design` | JWT | Diseña `CourseBlueprint` completo desde `LearnerProfile` (validado con `validate_pedagogical_coherence`) |
| `POST` | `/api/v1/curriculum/courses/recalibrate` | JWT | Recalibra ruta desde `RecalibrationRequest` (prioriza `remedial_content` sobre `accelerate`) |
| `POST` | `/api/v1/curriculum/routes/generate` | JWT | Generación rápida de ruta por tema (`GenerateRouteRequest`, `language <= 10`) |
| `GET` | `/api/v1/curriculum/courses/me` | JWT | Lista `CourseBlueprint` diseñados del usuario autenticado (paginado) |
| `GET` | `/api/v1/curriculum/courses/{course_id}` | JWT | Obtiene un `CourseBlueprint` propio por `course_id` |
| `DELETE` | `/api/v1/curriculum/courses/{course_id}` | JWT | Elimina un `CourseBlueprint` propio por `course_id` (`204 No Content`) |
| `GET` | `/api/v1/curriculum/reviews` | JWT | Lista revisiones pedagógicas (estudiantes ven solo las propias; revisores pueden filtrar por `level_id`/`user_ref`) |
| `PATCH` | `/api/v1/curriculum/levels/{level_id}/approve` | JWT (`admin`, `instructor`, `reviewer`) | Revisión pedagógica asistida; si se aprueba, llama a `POST /api/v1/levels/internal/levels/{level_id}/approve` de learning-paths (`LevelApprovalContract`, con el revisor) usando la clave `curriculum:` |
| `GET` | `/api/v1/curriculum/internal/privacy/export/{user_ref}` | `X-API-KEY` | Exportación DSAR interna de `course_blueprints` y `curriculum_reviews` |
| `DELETE` | `/api/v1/curriculum/internal/privacy/erasure/{user_ref}` | `X-API-KEY` | Supresión DSAR interna de `course_blueprints` y `curriculum_reviews` |
| `GET` | `/api/v1/training/` | JWT | Lista prácticas rápidas activas y paginadas (`topic`, `limit`, `offset`, sin `correct_option`) |
| `GET` | `/api/v1/training/random` | JWT | Práctica rápida aleatoria activa (opcionalmente filtrada por `topic`) |
| `POST` | `/api/v1/training/` | JWT (`admin`, `instructor`, `reviewer`) | Crea ejercicio de práctica rápida |
| `PATCH` | `/api/v1/training/{training_id}` | JWT (`admin`, `instructor`, `reviewer`) | Actualiza ejercicio de práctica rápida |
| `DELETE` | `/api/v1/training/{training_id}` | JWT (`admin`, `instructor`, `reviewer`) | Desactiva ejercicio de práctica rápida (`active=False`, `204 No Content`) |
| `POST` | `/api/v1/training/{training_id}/answer` | JWT | Evalúa la respuesta en servidor y retorna `{ training_id, correct, correct_option }` |

## Modelos de Datos (`app/models/curriculum.py`)
- `CourseBlueprintRecord` (`course_blueprints`): índices en `user_ref`, `topic`; `id` sincronizado con `CourseBlueprint.course_id`.
- `CurriculumReviewRecord` (`curriculum_reviews`): índices en `level_id`, `user_ref` (migración `0010_curriculum_reviews_user_ref`).
- `QuickTrainingRecord` (`quick_training`): índices en `topic`, `active`; seeding idempotente en `lifespan`.

## Perfil y consentimiento
- `POST /curriculum/courses/design` y `/courses/recalibrate` leen el perfil de learner-profile (`GET /profile/me` con el JWT del usuario); el perfil del cuerpo se ignora. Sin perfil o con el diagnóstico pendiente → 409 (`profile_required`, `diagnostic_pending`); learner-profile caído → 503.
- Sin consentimiento `ai_external_processing`, el diseño, la recalibración y `routes/generate` usan solo modelos locales (`ConsentChecker`, `PROFILE_URL`).

