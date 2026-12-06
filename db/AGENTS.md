# AGENTS.md — `db/`

## Rol del Componente
`db/` define el esquema relacional unificado de **KronLearn** y gestiona su evolución mediante **Alembic**.

## Convenciones y Restricciones
- **Única fuente de verdad**: Todo cambio de esquema se define en `models/unified_schema.py` y se versiona con una nueva migración en `alembic/versions/`.
- **Prohibido `create_all()` en producción**: Ningún microservicio debe depender de `Base.metadata.create_all()` en `ENV=prod`.
- **Cero contenidos educativos hardcodeados**: Prohibido reintroducir `INSERT`s o seeds estáticos de temáticas específicas (como liderazgo).
- **Migraciones no destructivas**: Toda evolución sobre datos existentes debe preservar integridad referencial y proveer rutas de backfill/rollback.

## Protocolo de Trabajo para Agentes
1. Revisar `docs/TECHNICAL.md` y `models/unified_schema.py` antes de proponer nuevas tablas o columnas.
2. Generar migración incremental en `alembic/versions/` con `upgrade()` y `downgrade()` reversibles.
3. Validar siempre con `PYTHONPATH=db python -m pytest db/tests -v`.

## Al modificar el módulo
1. Edita `db/models/unified_schema.py` usando tipado SQLAlchemy 2.0 (`Mapped[...]`, `mapped_column(...)`).
2. Crea una nueva revisión en `db/alembic/versions/` con `down_revision` apuntando a la revisión anterior (la última de `alembic/versions/`) implementando `upgrade()` y `downgrade()`.
3. Actualiza `db/tests/test_unified_schema.py` (número de revisiones, tablas y rollback) y `DATA_SCHEMA.md`.
4. Si la migración borra datos, márcala **destructiva** en su docstring y en `RUNBOOK.md` con el respaldo previo.

## Criterios de aceptación
1. `alembic.ini` y `alembic/env.py` cargan sin errores mediante `ScriptDirectory.from_config`.
2. Todas las migraciones en `alembic/versions/` mantienen `upgrade()` y `downgrade()` consistentes con `models/unified_schema.py`.
3. `UnifiedBase.metadata.create_all` y el round-trip relacional pasan en SQLite/PostgreSQL.
4. No existen seeds ni `INSERT`s estáticos acoplados a liderazgo.
