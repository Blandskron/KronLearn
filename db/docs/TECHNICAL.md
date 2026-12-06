# Documentación Técnica — `db/`

## Esquema
El inventario de tablas está en [`DATA_SCHEMA.md`](../../DATA_SCHEMA.md); las claves, índices y restricciones, en `models/unified_schema.py` (fuente de verdad) y en cada migración de `alembic/versions/`. La historia de migraciones con sus advertencias (destructivas, respaldos) está en [`RUNBOOK.md`](../../RUNBOOK.md).

## Ciclo de vida (`scripts/db_manager.py`)
- `install`: `alembic upgrade head`.
- `rollback --target -1|base`: `alembic downgrade`.
- `status`: revisión actual.
- `export-sql`: regenera `sql/schema_up.sql` y `sql/schema_down.sql` sin conexión.

## Retención (`scripts/retention_manager.py`)
Ejecutar a diario (`--dry-run` informa sin borrar). Plazos por defecto:

| Dato | Plazo | Acción |
|---|---|---|
| `points_transactions` | 365 días (`--points-ledger-days`) | Por usuario, los movimientos más antiguos se reemplazan por uno `source = consolidated` con su suma y el último `balance_after`; el saldo no cambia. Las insignias que apuntaban a ellos quedan con `source_transaction_id = NULL`. Idempotente |
| `user_study_days` | 365 días (`--study-days-days`) | Se borran (la racha vive en `user_streaks`) |
| `points_award_rejections` | 90 días (`--award-rejections-days`) | Se borran |

## Limitaciones conocidas
- `0011` inspecciona las FK reales al aplicarse con conexión. Sin conexión (`db_manager.py export-sql`) usa los nombres por defecto de PostgreSQL (`evaluations_*_fkey`) con `DROP CONSTRAINT IF EXISTS`; si una instalación renombró esas FK, el SQL exportado no las elimina. `db/sql/schema_up.sql` aplicado en una base vacía produce el mismo esquema que `alembic upgrade head` (verificado con `pg_dump -s`).
