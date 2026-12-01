---
name: alembic-schema-evolution
description: Cómo evolucionar el esquema unificado de KronLearn en db/ mediante SQLAlchemy 2.0 y migraciones reversibles de Alembic.
---

# Evolución de Esquema con Alembic en `db/`

## Procedimiento
1. Edita `db/models/unified_schema.py` usando tipado SQLAlchemy 2.0 (`Mapped[...]`, `mapped_column(...)`).
2. Crea una nueva revisión en `db/alembic/versions/` con `down_revision` apuntando a la revisión anterior (`0001_initial_unified`, etc.) implementando `upgrade()` y `downgrade()`.
3. Actualiza `db/tests/test_unified_schema.py` para verificar nuevas tablas o restricciones.
4. Ejecuta:
   ```bash
   PYTHONPATH=db python -m pytest db/tests -v
   ```
