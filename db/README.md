# `db/`

Módulo de gobernanza de datos y migraciones **Alembic** para el esquema unificado multi-temática de **KronLearn** (`kronlearn_db`).

Toda creación, inicialización y migración de tablas está centralizada aquí. Los microservicios en `backend/` únicamente operan sobre los datos mediante consultas y transacciones de negocio.

## Estructura

```text
db/
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/0001_initial_unified_schema.py
├── models/unified_schema.py      # Única fuente de verdad SQLAlchemy 2.0
├── tests/test_unified_schema.py
├── AGENTS.md
└── docs/
    ├── TECHNICAL.md
    └── QUALITY_GATES.md
```

## Ejecución de Migraciones

```bash
cd db
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/kronlearn_db alembic upgrade head
```

## Pruebas

```bash
PYTHONPATH=db python -m pytest db/tests -v
```
