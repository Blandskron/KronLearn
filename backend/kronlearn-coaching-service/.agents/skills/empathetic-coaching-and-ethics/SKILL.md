---
name: empathetic-coaching-and-ethics
description: Cómo extender reglas de detección emocional, filtro ético (bias_guard) y detección de fatiga en kronlearn-coaching-service.
---

# Acompañamiento y Filtro Ético en `kronlearn-coaching-service`

## Procedimiento
1. Agrega nuevas reglas éticas en `_BIASED_PHRASES` (`app/schemas/coaching.py`); `apply_bias_guard` las aplicará automáticamente con `re.IGNORECASE`.
2. Garantiza que todo método nuevo en `CoachingRepository` ejecute `db.commit()` explícitamente.
3. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-coaching-service python -m pytest backend/kronlearn-coaching-service/tests -v
   ```
