# Documentación Técnica — `curriculum`

## Endpoints

| Método | Ruta | Auth / RBAC | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad y verificación de BD (`SELECT 1`) |
| `POST` | `/api/v1/curriculum/courses/design` | KronIAM Bearer | Diseña `CourseBlueprint` completo desde `LearnerProfile` (validado con `validate_pedagogical_coherence`) |
| `POST` | `/api/v1/curriculum/courses/recalibrate` | KronIAM Bearer | Recalibra ruta desde `RecalibrationRequest` (prioriza `remedial_content` sobre `accelerate`) |
| `POST` | `/api/v1/curriculum/routes/generate` | KronIAM Bearer | Generación rápida de ruta por tema (`GenerateRouteRequest`, `language <= 10`) |
| `GET` | `/api/v1/curriculum/courses/me` | KronIAM Bearer | Lista `CourseBlueprint` diseñados del usuario autenticado (paginado) |
| `GET` | `/api/v1/curriculum/courses/{course_id}` | KronIAM Bearer | Obtiene un `CourseBlueprint` propio por `course_id` |
| `DELETE` | `/api/v1/curriculum/courses/{course_id}` | KronIAM Bearer | Elimina un `CourseBlueprint` propio por `course_id` (`204 No Content`) |
| `GET` | `/api/v1/curriculum/reviews` | KronIAM Bearer | Lista revisiones pedagógicas (estudiantes ven solo las propias; revisores pueden filtrar por `level_id`/`user_ref`) |
| `PATCH` | `/api/v1/curriculum/levels/{level_id}/approve` | KronIAM Bearer (`admin`, `instructor`, `reviewer`) | Revisión pedagógica asistida; si se aprueba, llama a `POST /api/v1/levels/internal/levels/{level_id}/approve` de learning-paths (`LevelApprovalContract`, con el revisor) usando `svc-curriculum` (`service.curriculum`) o respaldo `curriculum:` |
| `GET` | `/api/v1/curriculum/internal/privacy/export/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Exportación DSAR interna de `course_blueprints` y `curriculum_reviews` |
| `DELETE` | `/api/v1/curriculum/internal/privacy/erasure/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Supresión DSAR interna de `course_blueprints` y `curriculum_reviews` |
| `GET` | `/api/v1/training/` | KronIAM Bearer | Lista prácticas rápidas activas y paginadas (`topic`, `limit`, `offset`, sin `correct_option`) |
| `GET` | `/api/v1/training/random` | KronIAM Bearer | Práctica rápida aleatoria activa (opcionalmente filtrada por `topic`) |
| `POST` | `/api/v1/training/` | KronIAM Bearer (`admin`, `instructor`, `reviewer`) | Crea ejercicio de práctica rápida |
| `PATCH` | `/api/v1/training/{training_id}` | KronIAM Bearer (`admin`, `instructor`, `reviewer`) | Actualiza ejercicio de práctica rápida |
| `DELETE` | `/api/v1/training/{training_id}` | KronIAM Bearer (`admin`, `instructor`, `reviewer`) | Desactiva ejercicio de práctica rápida (`active=False`, `204 No Content`) |
| `POST` | `/api/v1/training/{training_id}/answer` | KronIAM Bearer | Evalúa la respuesta en servidor y retorna `{ training_id, correct, correct_option }` |

## Modelos de Datos (`app/models/curriculum.py`)
- `CourseBlueprintRecord` (`course_blueprints`): índices en `user_ref`, `topic`; `id` sincronizado con `CourseBlueprint.course_id`.
- `CurriculumReviewRecord` (`curriculum_reviews`): índices en `level_id`, `user_ref` (migración `0010_curriculum_reviews_user_ref`).
- `QuickTrainingRecord` (`quick_training`): índices en `topic`, `active`; seeding idempotente en `lifespan`.

## Perfil y consentimiento
- `POST /curriculum/courses/design` y `/courses/recalibrate` leen el perfil de learner-profile (`GET /profile/me` propagando el token Bearer del usuario); el perfil del cuerpo se ignora. Sin perfil o con el diagnóstico pendiente → 409 (`profile_required`, `diagnostic_pending`); learner-profile caído → 503.
- Sin consentimiento `ai_external_processing`, el diseño, la recalibración y `routes/generate` usan solo modelos locales (`ConsentChecker`, `PROFILE_URL`).

