# Documentación Técnica — `learning-paths` (3.0.0)

Cursos, niveles y preguntas del estudiante; corrección en el servidor, progreso, puntos y certificación. Los contratos públicos viven en `kronlearn_shared.contracts.learning_paths` (1.0.0) y las rutas que usan otros servicios en `LEARNING_PATHS_ENDPOINTS`.

## Endpoints

Errores con el sobre `ErrorResponse` compartido (`error_code`, `message`, `trace_id`); los de dominio llevan `detail.code`.

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready`, `/metrics` | Pública (`/metrics` con `METRICS_TOKEN` si se define; nginx no lo expone) | Observabilidad |
| `POST` | `/api/v1/levels/courses/materialize` | KronIAM Bearer | Recibe solo `{course_id}`; pide el `CourseBlueprint` a curriculum (`CURRICULUM_ENDPOINTS["course_me"]`, propagando el token Bearer del estudiante) y crea el curso con el MISMO id, 10 lecciones de 10 preguntas escritas por evaluation (respaldo de plantillas marcado) y sus `learning_outcomes`. Idempotente: 201 al crear, 200 si ya existía. 404 `blueprint_not_found`, 409 `course_id_conflict`, 503 `curriculum_unavailable`, 502 `invalid_blueprint` |
| `GET` | `/api/v1/levels/me` | KronIAM Bearer | Solo lectura. `CourseTreeContract[]`: estado único por nivel (`locked`, `available`, `in_progress`, `passed`), mejor puntaje, origen, si certifica, `completed_at` y `certificate_code` |
| `GET` | `/api/v1/levels/me/summary` | KronIAM Bearer | `LearningProgressSummaryContract`: conteos de cursos, niveles y certificados (activities) |
| `GET` | `/api/v1/levels/{level_id}/questions` | KronIAM Bearer | Preguntas sin clave ni explicación; 403 `level_forbidden` o `level_locked`, 404 `level_not_found` |
| `POST` | `/api/v1/levels/evaluate` | KronIAM Bearer | `EvaluateLevelResultContract`: corrige en el servidor y devuelve `question_results` (acierto y explicación, sin la letra) y `certifiable`. 400 `duplicate_answer`, 422 `unknown_question`, 429 `attempt_cooldown` con `Retry-After` tras `LEVEL_ATTEMPTS_PER_HOUR` (3) intentos por nivel |
| `POST` | `/api/v1/levels/internal/levels/{level_id}/approve` | KronIAM Bearer (`service.*`) o `X-API-KEY` de `LEVEL_APPROVAL_ALLOWED_SERVICES` (`curriculum`) | Aprobación pedagógica (`LevelApprovalContract` → `LevelApprovalResultContract` con el siguiente nivel). Idempotente, sin puntos; deja constancia del servicio y el revisor. 403 `service_forbidden`, 404 `level_not_found` si el nivel no es del estudiante |
| `POST` | `/api/v1/levels/internal/sync/retry` | KronIAM Bearer (`service.ops`) o `X-API-KEY` de `SYNC_RETRY_ALLOWED_SERVICES` (`ops`) | Reenvía a activities los cursos con `sync_status` `pending` o `failed`: `{attempted, synced, failed}` |
| `GET` | `/api/v1/levels/internal/privacy/export/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Exportación ARCO para learner-profile: cursos personalizados, progreso por nivel, historial de intentos y cursos completados (con código de certificado) |
| `DELETE` | `/api/v1/levels/internal/privacy/erasure/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Supresión ARCO en una transacción, idempotente: `{service, deleted: {tabla: filas}}` (cursos personalizados con sus niveles y preguntas, progreso por nivel, intentos y cursos completados; los cursos de catálogo (`is_catalog_seed`) no se borran) |

Retirados en 3.0.0: `GET /api/v1/certificaciones` (compatibilidad en español; el frontend usa `/levels/me`) y `POST /api/v1/levels/{user_ref}/generate-next` (reemplazado por la aprobación interna). Los tokens `IA_LEVELS_TOKEN` e `IA_CURRICULUM_TOKEN` ya no se aceptan: cada servicio usa su cuenta de servicio KronIAM (`svc-<servicio>`, rol `service.<servicio>`) con respaldo a `INTERNAL_API_KEYS`.

Al borrar un curso personalizado, PostgreSQL elimina en cascada lo que cuelga de él en otros servicios (módulos, actividades y glosario del curso, y el progreso sobre ellos). Los endpoints de privacidad aceptan cuentas de servicio KronIAM (`service.*`) o `INTERNAL_API_KEYS`.

## Integridad de evaluación
- Las opciones de cada pregunta se barajan al crearla (`secrets.SystemRandom`), así que la clave no sigue un patrón; la migración `0017` rebarajó las existentes.
- Otorgan puntos (50 por nivel, 200 por curso) y certificado los cursos de origen `blueprint` y los de catálogo con 10 lecciones o más; en estos el certificado espera la revisión del instructor. Los cursos de autoría propia creados antes del Ciclo 5 siguen siendo de práctica.
- Certificado: 10 lecciones de 10 preguntas, todas aprobadas y promedio ≥ `CERTIFICATE_MIN_AVERAGE` (70 %).
- El enfriamiento cuenta los intentos de `level_attempts` de la última hora, así que se comparte entre réplicas.

## Banco de preguntas (Ciclo 3, decisión D4)
- Al materializar, cada nivel pide sus preguntas a evaluation (`EVALUATION_ENDPOINTS["generate_questions"]`, identidad `levels:`). Solo viajan tema, título y objetivos del nivel; nunca datos del estudiante.
- Hasta `QUESTION_GENERATION_CONCURRENCY` peticiones a la vez, cada una con `QUESTION_GENERATION_TIMEOUT_SECONDS` y todas dentro de `QUESTION_GENERATION_BUDGET_SECONDS`. Solo se aceptan preguntas de 4 opciones que cumplen `GeneratedQuestionContract`; se barajan igual que las demás.
- Lo que falta se completa con plantillas. Cada nivel queda `llm`, `mixed` o `template` en `generation_metadata.question_sources` y el curso en `generation_metadata.question_source` (expuesto en `CourseTreeContract.question_source`).
- Un curso solo de plantillas es de práctica: no da puntos ni certificado, y la corrección lo explica. Los cursos anteriores al Ciclo 3 no tienen marca y conservan su condición.
- Si dos peticiones materializan el mismo curso a la vez, la segunda devuelve el curso de la primera (200).
- **Regeneración:** `POST /api/v1/levels/internal/questions/regenerate?limit=20` (identidad de `QUESTION_REGEN_ALLOWED_SERVICES`, por defecto `ops`) o `python -m app.scripts.regenerate_questions [límite]` vuelven a pedir a evaluation las preguntas de los niveles de respaldo que nadie rindió ni aprobó. Los niveles ya rendidos conservan sus preguntas; el curso recalcula `question_source` y, si deja de ser solo de plantillas, vuelve a certificar. Idempotente.

## Catálogo de instructores (Ciclo 5, decisión D1)
| Método | Ruta | Acceso | Qué hace |
| --- | --- | --- | --- |
| `GET` | `/api/v1/levels/catalog` | KronIAM Bearer | Cursos publicados (versión vigente, títulos de lecciones, sin preguntas) y si el usuario ya se inscribió |
| `POST` | `/api/v1/levels/catalog/{id}/enroll` | KronIAM Bearer | Crea la copia propia del estudiante (`source=catalog`, opciones barajadas). 201; 200 si ya estaba inscrito; 409 `catalog_not_available` si no está publicado |
| `GET`/`POST` | `/api/v1/levels/catalog/authoring` | `AUTHORING_ROLES` | Lista los cursos del autor (los administradores ven todos) / crea un borrador |
| `GET`/`PUT`/`DELETE` | `/api/v1/levels/catalog/authoring/{id}` | autor o administrador | Borrador con claves, versiones, inscritos y `publish_issues`. Borrar solo si nunca se publicó (409 `catalog_course_published`); un curso ajeno responde 404 |
| `POST` | `/api/v1/levels/catalog/authoring/{id}/publish` | autor | Valida (cada lección con 10 preguntas completas y la clave entre las opciones; 422 `catalog_not_publishable`) y congela una versión nueva. Sin cambios no crea otra |
| `POST` | `/api/v1/levels/catalog/authoring/{id}/archive` | autor | Retira el curso del catálogo; los inscritos conservan su copia |
| `GET` | `/api/v1/levels/catalog/reviews?status=` | autor | Revisiones de certificado de sus cursos (por defecto `pending`) |
| `POST` | `/api/v1/levels/catalog/reviews/{id}/approve` · `/reject` | autor del curso | Aprobar emite el certificado con la identidad `levels:` (502 `certificate_issuer_failed` deja la revisión pendiente); rechazar exige comentario (422 `review_note_required`) |

- Publicar crea una fila inmutable en `catalog_course_versions`; quien ya está inscrito conserva su copia, su progreso y sus intentos. Editar el borrador no cambia nada publicado hasta volver a publicar.
- Al completar un curso de catálogo con el criterio D3 se abre una revisión (`certificate_reviews`, con el nombre del estudiante para el diploma). Si el instructor la rechaza y el estudiante vuelve a aprobar una lección, la revisión vuelve a quedar pendiente. El árbol (`CourseTreeContract.certificate_review`, `certificate_review_note`) y la corrección (`EvaluateLevelResultContract.certificate_review`) muestran el estado.
- Avisos (`app/services/notifier.py`, contrato de notificaciones 2.0.0): abrir o reabrir una revisión avisa al autor (`certificate_review_requested`, sin datos del estudiante); aprobar o rechazar avisa al estudiante (`certificate_review_decided`, con el comentario del rechazo o el código del certificado). Salen después de responder (`BackgroundTasks`) con `idempotency_key` por revisión y estado; un fallo de notifications no revierte nada. Completar un curso de blueprint no avisa: el estudiante ve el certificado en la corrección.
- Cada lección del borrador tiene `content_markdown` (lectura, hasta 20 000 caracteres) y `estimated_minutes`. Al inscribirse, learning-paths envía a activities una actividad de lectura por lección (la del autor o, si no escribió, sus objetivos), con el mismo `sync_status` y reintento (`/levels/internal/sync/retry`) que los cursos de blueprint. La inscripción no depende de activities.
- La ruta de autoría propia `POST /api/v1/levels/courses` se retiró: los instructores publican en el catálogo.

## Arquitectura (`app/services/`)
- `course_builder`: materialización desde curriculum y completado a 10 × 10 (solo al crear; `app/scripts/complete_courses.py` para cursos antiguos).
- `question_generation`: preguntas de evaluation por nivel, presupuesto de tiempo y mezcla con el respaldo.
- `question_bank`: barajado y plantillas de respaldo.
- `activities_sync`: lotes de actividades y glosario con los contratos de activities, reintentos y `sync_status`.
- `catalog`: autoría con borrador y versiones, inscripción y revisión de certificados.
- `notifier`: avisos de la revisión de certificados hacia notifications (`NOTIFICATIONS_URL`).
- `certification`: emisión en certificates (con el token Bearer del estudiante o solo con la identidad `levels:`).
- `evaluation`: corrección, enfriamiento, puntos y certificado (o revisión, en el catálogo).
- `progress`: árbol, resumen, acceso a niveles y aprobación pedagógica. Las lecturas no escriben.

## Configuración
`APP_ENV` (acepta `ENV` una versión; en producción oculta `/docs`), `INTERNAL_API_KEYS`, `LEVEL_APPROVAL_ALLOWED_SERVICES`, `METRICS_TOKEN`, `SYNC_RETRY_ALLOWED_SERVICES`, `QUESTION_REGEN_ALLOWED_SERVICES`, `CURRICULUM_URL`, `AUTHORING_ROLES`, `LEVEL_ATTEMPTS_PER_HOUR`, `CERTIFICATE_MIN_AVERAGE`, `QUESTION_GENERATION_ENABLED`, `QUESTION_GENERATION_CONCURRENCY`, `QUESTION_GENERATION_TIMEOUT_SECONDS`, `QUESTION_GENERATION_BUDGET_SECONDS`, `POINTS_PER_LEVEL`, `POINTS_COURSE_BONUS` y las URL de gamification, certificates, evaluation y activities.

## Métricas
`kronlearn_learning_paths_courses_created_total{source}`, `kronlearn_learning_paths_level_attempts_total{result}`, `kronlearn_learning_paths_attempt_cooldowns_total`, `kronlearn_learning_paths_certificates_total{outcome}` (`issued`, `policy_unmet`, `issuer_failed`) `kronlearn_learning_paths_level_approvals_total{service}`, `kronlearn_learning_paths_level_questions_total{source}` (`llm`, `mixed`, `template`), `kronlearn_learning_paths_question_regenerations_total{outcome}`, `kronlearn_learning_paths_catalog_publications_total{action}`, `kronlearn_learning_paths_catalog_enrollments_total`, `kronlearn_learning_paths_certificate_reviews_total{outcome}` y `kronlearn_learning_paths_activity_syncs_total{outcome}`. Ninguna se etiqueta por usuario ni por curso.

## Modelos de Datos (`app/models/level.py`)
- `Course` (`courses`), `CourseLevel` (`course_levels`), `LevelQuestion` (`level_questions`)
- `UserLevelProgress` (`user_level_progress`, estado `in_progress`/`passed`), `LevelAttempt` (`level_attempts`), `UserCourseCompletion` (`user_course_completions`)
- `course_levels` es único por `(course_id, order_index)`; `rubric_id` referencia la rúbrica del blueprint (sin tabla propia).
- `CatalogCourse` (`catalog_courses`), `CatalogCourseVersion` (`catalog_course_versions`), `CatalogEnrollment` (`catalog_enrollments`) y `CertificateReview` (`certificate_reviews`), desde la migración `0019`.
