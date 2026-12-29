# Esquema de Datos (`DATA_SCHEMA.md`)

Documentación canónica del modelo de datos de **KronLearn** (`kronlearn_db`), centralizado en [db/models/unified_schema.py](db/models/unified_schema.py) y versionado mediante Alembic en [db/alembic/versions/](db/alembic/versions/).

> **Principio rector:** La base de datos se crea y evoluciona únicamente desde `db/`. Los microservicios en `backend/` consumen una base de datos existente sin ejecutar DDL en tiempo de ejecución.

---

## Inventario de Tablas (`kronlearn_db`)

### Núcleo Educativo Universal y Gobernanza IA
| Tabla | Propósito |
| --- | --- |
| `learner_profiles` | Perfil cognitivo, temática objetivo, nivel previo, ritmo, idioma y estado del diagnóstico (`status`: `draft`/`diagnosed`, migración `0015`). Nombre y país cifrados; solo el tramo de edad. |
| `diagnostic_scenarios` | Escenarios diagnósticos generados dinámicamente por perfil. |
| `courses` | Cursos personalizados multi-temática con `parent_course_id`, `generation_metadata` (origen y payload de sincronización pendiente) y `sync_status` (`synced`, `pending`, `failed`). Un curso materializado conserva el id de su blueprint en curriculum. |
| `course_modules` | Módulos ordenados dentro de cada curso. |
| `course_levels` | Niveles de un curso (únicos por `(course_id, order_index)`); `rubric_id` referencia la rúbrica del blueprint, sin tabla propia. |
| `course_activities` | Actividades adaptativas vinculadas a niveles y temáticas. |
| `glossary_terms` | Glosario contextual por tema o curso. |
| `outbox_events` | Eventos de privacidad (`privacy.user_erasure_requested`) con los servicios pendientes de una supresión. Los eventos `profile.*` se eliminaron en `0015` (no tenían consumidor). |
| `ai_provider_configs` | Configuración dinámica de proveedores LLM (referenciando credenciales solo por nombre de variable de entorno). |
| `consent_records` | Registro granular de consentimientos y revocaciones (ISO/IEC TS 27560:2023). |
| `dsar_requests` | Trazabilidad de solicitudes ARCO/ARCOP (`export`, `delete`). |
| `privacy_audit_logs` | Auditoría de privacidad sin PII en claro (`actor_ref_hash`). |
| `user_identities` | Mapeo canónico `(issuer, subject) -> user_ref` de KronIAM (migración `0021`), con `organization_id` y `legacy_user_ref` para migración auditable sin enlazar nunca por correo. |

### Tablas Operativas por Microservicio
| Tabla | Servicio Consumidor |
| --- | --- |
| `course_blueprints`, `curriculum_reviews`, `quick_training` | `backend/curriculum` |
| `level_questions`, `user_level_progress` (estado `in_progress`/`passed`), `level_attempts` (historial de intentos), `user_course_completions` | `backend/learning-paths`. `course_levels` es único por `(course_id, order_index)`. Las rúbricas viven en el blueprint de curriculum (`rubrics` y `rubric_criteria` se retiraron en `0018`). Catálogo de instructores (`0019`): `catalog_courses` (borrador), `catalog_course_versions` (versiones publicadas e inmutables), `catalog_enrollments` (versión recibida y copia en `courses`) y `certificate_reviews` (revisión del instructor antes del certificado) |
| `user_activity_progress`, `user_flashcard_progress` | `backend/activities` / progreso granular y repaso espaciado SM-2 (el progreso por nivel vive en `user_level_progress`, learning-paths; `user_course_progress` y `ai_traces` se retiraron en `0016`) |
| `evaluations`, `evaluation_appeals`, `peer_reviews`, `debate_prompts`, `debate_answers` | `backend/evaluation` |
| `coaching_user_context`, `coaching_conversation_turns`, `coaching_interactions` | `backend/coaching` |
| `challenges`, `challenge_duel_scores` | `backend/challenges` |
| `user_points`, `points_transactions`, `user_streaks`, `user_study_days`, `user_badges`, `points_award_rejections` | `backend/gamification` (saldo, ledger, rachas, insignias, preferencia de visibilidad y rechazos por tope diario; única fuente de rangos) |
| `notifications` | `backend/notifications`. Desde `0020`: `issuer` (servicio emisor), `idempotency_key` (única por emisor y destinatario) y `read_at` |
| `certificates`, `certificate_credentials`, `certificate_audit_events` | `backend/certificates` (certificados emitidos, snapshots W3C VC 2.0 / SHA-256 y auditoría pseudonimizada) |

### Identidad Externa (KronIAM)
- La autenticación, emisión de sesiones OIDC, recuperación de contraseñas, organizaciones y roles viven en **KronIAM** (`blandskron/kroniam:1.1.0`, almacén propio en el volumen `kroniam_data`).
- En `kronlearn_db`, cada persona se identifica por el `sub` (UUID inmutable de KronIAM) en `user_ref`, con trazabilidad de `(issuer, subject)` y migración de usuarios heredados en `user_identities` (`0021_kroniam_user_identities`).

---

## Retención
Plazos y comandos de purga en [db/docs/TECHNICAL.md](db/docs/TECHNICAL.md#retención-scriptsretention_managerpy).

## Artefactos SQL Generados
- Instalación completa: [db/sql/schema_up.sql](db/sql/schema_up.sql)
- Reversión completa: [db/sql/schema_down.sql](db/sql/schema_down.sql)
