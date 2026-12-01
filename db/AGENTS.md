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
