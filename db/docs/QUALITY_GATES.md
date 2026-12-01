# Quality Gates — `db/`

## Criterios Obligatorios
1. `alembic.ini` y `alembic/env.py` cargan sin errores mediante `ScriptDirectory.from_config`.
2. Todas las migraciones en `alembic/versions/` mantienen `upgrade()` y `downgrade()` consistentes con `models/unified_schema.py`.
3. `UnifiedBase.metadata.create_all` y el round-trip relacional pasan en SQLite/PostgreSQL.
4. No existen seeds ni `INSERT`s estáticos acoplados a liderazgo.

## Comando de Verificación

```bash
PYTHONPATH=db python -m pytest db/tests -v
```
