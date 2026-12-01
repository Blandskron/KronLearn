# Documentación Técnica — `kronlearn-curriculum-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad |
| `POST` | `/api/v1/curriculum/courses/design` | JWT | Diseña `CourseBlueprint` completo desde `LearnerProfile` |
| `POST` | `/api/v1/curriculum/courses/recalibrate` | JWT | Recalibra ruta desde `RecalibrationRequest` |
| `POST` | `/api/v1/curriculum/routes/generate` | JWT | Generación rápida de ruta por tema |
| `GET` | `/api/v1/curriculum/courses/me` | JWT | Lista cursos diseñados del usuario |
| `PATCH` | `/api/v1/curriculum/levels/{level_id}/approve` | JWT | Revisión pedagógica y trigger a `LEVELS_URL` |
| `GET` | `/api/v1/training/` | JWT | Lista prácticas rápidas activas y paginadas |
| `GET` | `/api/v1/training/random` | JWT | Práctica rápida aleatoria activa |
| `POST` | `/api/v1/training/` | JWT | Crea ejercicio de práctica rápida |

## Modelos de Datos (`app/models/curriculum.py`)
- `CourseBlueprintRecord` (`course_blueprints`)
- `CurriculumReviewRecord` (`curriculum_reviews`)
- `QuickTrainingRecord` (`quick_training`)
