# `db/`

Módulo de gobernanza de datos y migraciones **Alembic** para el esquema unificado multi-temática de **KronLearn** (`kronlearn_db`).

Toda creación, inicialización y migración de tablas está centralizada aquí. Los microservicios en `backend/` únicamente operan sobre los datos mediante consultas y transacciones de negocio.

## Estructura

```text
db/
├── alembic.ini
├── Dockerfile
├── alembic/
│   ├── env.py
│   └── versions/
│       ├── 0001_initial_unified_schema.py
│       └── 0002_universal_ai_config.py
├── models/unified_schema.py      # Única fuente de verdad SQLAlchemy 2.0
├── scripts/db_manager.py         # CLI de ciclo de vida (install, rollback, status, export-sql)
├── sql/
│   ├── schema_up.sql             # DDL completo generado desde Alembic (install)
│   └── schema_down.sql           # DDL completo de reversión (rollback)
├── tests/test_unified_schema.py
├── AGENTS.md
└── docs/
    ├── TECHNICAL.md
    └── QUALITY_GATES.md
```

## Instalación, Rollback y Exportación SQL

```bash
# Instalar esquema completo (alembic upgrade head)
python db/scripts/db_manager.py install

# Revertir última migración o todo el esquema (alembic downgrade)
python db/scripts/db_manager.py rollback --target -1
python db/scripts/db_manager.py rollback --target base

# Exportar DDL SQL legible (sql/schema_up.sql y sql/schema_down.sql)
python db/scripts/db_manager.py export-sql
```

## Pruebas

```bash
PYTHONPATH=db python -m pytest db/tests -v
```
