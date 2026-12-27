# Documentación Técnica — `db/`

## Esquema
El inventario de tablas está en [`DATA_SCHEMA.md`](../../DATA_SCHEMA.md); las claves, índices y restricciones, en `models/unified_schema.py` (fuente de verdad) y en cada migración de `alembic/versions/`. La historia de migraciones con sus advertencias (destructivas, respaldos) está en [`RUNBOOK.md`](../../RUNBOOK.md).

## Ciclo de vida (`scripts/db_manager.py`)
- `install`: `alembic upgrade head`.
- `rollback --target -1|base`: `alembic downgrade`.
- `status`: revisión actual.
- `export-sql`: regenera `sql/schema_up.sql` y `sql/schema_down.sql` sin conexión.

## Migración de usuarios a KronIAM (`scripts/migrate_user_refs_to_kroniam.py`)
Re-llavea de forma transaccional e idempotente todas las columnas de referencia de usuario de `kronlearn_db` desde los enteros heredados (`auth_user.id`) hacia el UUID `sub` de KronIAM, validando ausencia de colisiones previas y registrando cada vínculo `(issuer, subject) -> user_ref` en `user_identities` (`0021_kroniam_user_identities`). Soporta `--dry-run`.

## Retención (`scripts/retention_manager.py`)
Ejecutar a diario (`--dry-run` informa sin borrar). Plazos por defecto:

| Dato | Plazo | Acción |
|---|---|---|
| `points_transactions` | 365 días (`--points-ledger-days`) | Por usuario, los movimientos más antiguos se reemplazan por uno `source = consolidated` con su suma y el último `balance_after`; el saldo no cambia. Las insignias que apuntaban a ellos quedan con `source_transaction_id = NULL`. Idempotente |
| `user_study_days` | 365 días (`--study-days-days`) | Se borran (la racha vive en `user_streaks`) |
| `points_award_rejections` | 90 días (`--award-rejections-days`) | Se borran |
| `notifications` leídas | 90 días desde su creación (`--notifications-read-days`) | Se borran |
| `notifications` no leídas | 180 días (`--notifications-unread-days`) | Se borran |

**Limpieza manual de avisos antiguos** (`--scrub-notification-refs`, admite `--dry-run`): quita `from_user`, `actor_ref` y demás `user_ref` de terceros de los payloads de avisos de retos anteriores al contrato 1.0.0 de notificaciones, y el texto del retador que esos avisos guardaban en `message`. Es irreversible y no corre con la purga diaria: requiere aprobación humana y respaldo previo (`pg_dump -t notifications`). El servicio ya no muestra ni exporta esas claves; la limpieza solo las retira de la tabla.

## Limitaciones conocidas
- `0011` inspecciona las FK reales al aplicarse con conexión. Sin conexión (`db_manager.py export-sql`) usa los nombres por defecto de PostgreSQL (`evaluations_*_fkey`) con `DROP CONSTRAINT IF EXISTS`; si una instalación renombró esas FK, el SQL exportado no las elimina. `db/sql/schema_up.sql` aplicado en una base vacía produce el mismo esquema que `alembic upgrade head` (verificado con `pg_dump -s`).
