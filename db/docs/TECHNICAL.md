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
| `user_points` | Saldo de puntos por usuario (proyección del ledger) y `hidden_from_leaderboard` (`0014`, `false` por defecto) | PK `user_ref`, `ix_user_points_ranking (total_points DESC, user_ref)` |
| `points_transactions` | Ledger inmutable de puntos (migración `0012`) | PK `id`, `UNIQUE (issuer_service, user_ref, idempotency_key)`, `ix_points_transactions_user_created`, `CHECK balance_after >= 0` |
| `user_streaks` | Racha por usuario: actual, máxima, último día local de estudio, protectores y zona horaria (migración `0013`) | PK `user_ref`, `CHECK current_streak >= 0`, `CHECK longest_streak >= current_streak`, `CHECK freezes_available >= 0` |
| `user_study_days` | Un registro por usuario y día local con estudio (evidencia de la racha, `0013`) | PK `(user_ref, study_date)` |
| `user_badges` | Insignias obtenidas con la transacción que las originó (`0013`; backfill de insignias de rango por saldo) | PK `id`, `UNIQUE (user_ref, badge_code)`, FK `source_transaction_id -> points_transactions.id ON DELETE SET NULL` |
| `points_award_rejections` | Otorgamientos de XP rechazados por el tope diario por emisor (`0014`): emisor, origen, puntos, clave y motivo | PK `id`, `ix_points_award_rejections_issuer_created`, `ix_points_award_rejections_user` |

## Retención (`scripts/retention_manager.py`)
Ejecutar a diario (`--dry-run` informa sin borrar). Plazos por defecto:

| Dato | Plazo | Acción |
|---|---|---|
| `points_transactions` | 365 días (`--points-ledger-days`) | Por usuario, los movimientos más antiguos se reemplazan por uno `source = consolidated` con su suma y el último `balance_after`; el saldo no cambia. Las insignias que apuntaban a ellos quedan con `source_transaction_id = NULL`. Idempotente |
| `user_study_days` | 365 días (`--study-days-days`) | Se borran (la racha vive en `user_streaks`) |
| `points_award_rejections` | 90 días (`--award-rejections-days`) | Se borran |

## Limitaciones conocidas
- `0011` inspecciona las FK reales al aplicarse con conexión. Sin conexión (`db_manager.py export-sql`) usa los nombres por defecto de PostgreSQL (`evaluations_*_fkey`) con `DROP CONSTRAINT IF EXISTS`; si una instalación renombró esas FK, el SQL exportado no las elimina. `db/sql/schema_up.sql` aplicado en una base vacía produce el mismo esquema que `alembic upgrade head` (verificado con `pg_dump -s`).
