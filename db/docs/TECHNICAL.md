# Documentación Técnica — `kronlearn-db`

## Tablas del Esquema Unificado (`UnifiedBase`)

| Tabla | Propósito | Claves / Índices |
|---|---|---|
| `learner_profiles` | Perfil cognitivo y tema objetivo del estudiante | PK `id`, `ix_learner_profiles_user_ref` |
| `courses` | Cursos dinámicos universales (o seed opcional) | PK `id`, FK `profile_id -> learner_profiles.id` |
| `course_modules` | Módulos ordenados de un curso | PK `id`, FK `course_id`, `idx_course_modules_order` |
| `rubrics` / `rubric_criteria` | Rúbricas dinámicas con criterios y pesos | PK `id`, FK `rubric_id -> rubrics.id` |
| `course_levels` | Niveles dentro de un módulo vinculados a rúbrica | PK `id`, FK `module_id`, FK `rubric_id` |
| `course_activities` | Actividades adaptadas (`lesson`, `quiz`, `practice`, etc.) | PK `id`, FK `level_id` |
| `glossary_terms` | Glosario contextual por tema o curso | PK `id`, `idx_glossary_topic_term` |
| `user_course_progress` / `user_activity_progress` | Progreso por nivel y por actividad | `UniqueConstraint` `(user_ref, level_id)` / `(user_ref, activity_id)` |
| `evaluations` | Resultados de evaluación y señal de adaptación | PK `id`, FK `course_id`, FK `level_id`, FK `rubric_id` |
| `ai_traces` | Auditoría de ejecuciones IA (`trace_id`, modelo, latencia) | PK `id`, `ix_ai_traces_trace_id` |
| `outbox_events` | Eventos transaccionales para orquestación asíncrona | PK `id`, `idx_outbox_pending` |
