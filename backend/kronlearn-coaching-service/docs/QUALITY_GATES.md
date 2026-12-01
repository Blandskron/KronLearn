# Quality Gates — `kronlearn-coaching-service`

1. La memoria conversacional (`emotional_state`, `key_points`, turnos) persiste entre llamadas `init` -> `continue` -> `init`.
2. `apply_bias_guard` detecta y reemplaza frases sesgadas en mayúsculas/minúsculas.
3. `/fatigue-events` responde en `es` o `en` según `request.language`.

```bash
PYTHONPATH=backend/kronlearn-coaching-service python -m pytest backend/kronlearn-coaching-service/tests -v
```
