# Documentación Técnica — `kronlearn-activities-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health` | Pública | Estado básico del servicio |
| `GET` | `/ready` | Pública | Verificación de conectividad DB (`SELECT 1`, `pool_pre_ping=True`) |
| `GET` | `/api/v1/activities/progress-summary` | JWT | Resumen consolidado (perfil, puntos, lecciones/actividades completadas, promedio de avance, rango y `degraded_services`) |
| `GET` | `/api/v1/activities/achievements` | JWT | Lista insignias de gamificación por puntaje y `degraded_services` |
| `POST` | `/api/v1/activities/achievements/{level}/claim` | JWT | Reclama insignia de hito (`409` si faltan puntos, `503` si gamificación degradada; alias deprecated `/issue`). No emite certificados PDF (exclusivos de `levels-service` 10×10 + rúbrica). |
| `GET` | `/api/v1/activities/` | JWT | Listado paginado (`course_id`, `level_id`, `topic`, `kind`, `limit`, `offset`) con `my_progress` del usuario en una sola consulta |
| `POST` | `/api/v1/activities/` | `X-API-KEY` o JWT admin/instructor | Crea una actividad (serializa `metadata` en JSON) |
| `POST` | `/api/v1/activities/batch` | `X-API-KEY` o JWT admin/instructor | Upsert idempotente en lote desde `CourseBlueprint` (`ActivityBatchSyncIn`) |
| `GET` | `/api/v1/activities/progress/me` | JWT | Lista progreso granular del usuario autenticado |
| `GET` | `/api/v1/activities/{activity_id}` | JWT | Detalle de actividad |
| `GET` | `/api/v1/activities/{activity_id}/progress` | JWT | Consulta progreso/notas/artefactos del usuario en la actividad |
| `POST` | `/api/v1/activities/{activity_id}/progress` | JWT | Upsert idempotente de progreso (`progress_ratio`/`progress_percentage`, `artifacts <= 16 KB`, `notes <= 5000`) |
| `POST` | `/api/v1/glossary/` | `X-API-KEY` o JWT admin/instructor | Upsert idempotente de término por `(topic, term)` |
| `POST` | `/api/v1/glossary/batch` | `X-API-KEY` o JWT admin/instructor | Upsert idempotente en lote de `CourseBlueprint.glossary_terms` (`GlossaryBatchSyncIn`) |
| `GET` | `/api/v1/glossary/tree` | JWT | Árbol paginado de términos agrupados por tema (`search`, `course_id`, `limit`, `offset`; alias `/glosario/tree`) |
| `GET` | `/api/v1/glossary/{topic}` | JWT | Términos de un tema (coincidencia exacta prioritaria; alias `/glosario/{topic}`) |
| `GET` | `/api/v1/glossary/flashcards/due` | JWT | Tarjetas SM-2 del usuario (`due_only`, `topic`, `limit`; alias `/glosario/flashcards/due`) |
| `POST` | `/api/v1/glossary/flashcards/{term_id}/review` | JWT | Registra calificación SM-2 (`quality: 1..5`) y actualiza intervalo/próximo repaso (alias `/glosario/flashcards/{term_id}/review`) |
| `GET` | `/api/v1/activities/internal/privacy/export/{user_ref}` | `X-API-KEY` | Exportación ARCO para learner-profile: progreso por actividad (con título, artefactos y notas) y repasos de flashcards |
| `DELETE` | `/api/v1/activities/internal/privacy/erasure/{user_ref}` | `X-API-KEY` | Supresión ARCO en una transacción, idempotente: `{service, deleted: {tabla: filas}}` (`user_activity_progress`, `user_flashcard_progress`; actividades y glosario son contenido compartido y se conservan) |

Los endpoints de privacidad solo aceptan `INTERNAL_API_KEYS` (no `IA_ACTIVITIES_TOKEN` ni JWT de administrador).

## Modelos de Datos (`app/models/activity.py`)
- `Activity` (`course_activities`, índice compuesto `(course_id, level_id)`)
- `UserActivityProgress` (`user_activity_progress`, `uq_user_activity_progress`)
- `GlossaryTerm` (`glossary_terms`, `uq_glossary_topic_term`)
- `UserFlashcardProgress` (`user_flashcard_progress`, `uq_user_flashcard_progress`)
