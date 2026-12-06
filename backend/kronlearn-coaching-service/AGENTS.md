# AGENTS.md — `kronlearn-coaching-service`

## Responsabilidad del Servicio
Mantiene el contexto conversacional y emocional del estudiante, genera acompañamiento empático agnóstico al tema, aplica filtro ético (`apply_bias_guard`) y evalúa fatiga cognitiva.

## Restricciones y Convenciones
- **Persistencia transaccional**: Toda mutación en `CoachingRepository` debe finalizar con `db.commit()` (prohibido usar solo `flush()`).
- **Filtro ético case-insensitive**: `apply_bias_guard` debe neutralizar frases sesgadas sin importar mayúsculas/minúsculas.
- **Agnóstico al tema**: Adapta respuestas al `current_topic` del usuario y al idioma solicitado (`es` / `en`).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-coaching-service python -m pytest backend/kronlearn-coaching-service/tests -v`.

## Al modificar el módulo
1. Agrega nuevas reglas éticas en `_BIASED_PHRASES` (`app/schemas/coaching.py`); `apply_bias_guard` las aplicará automáticamente con `re.IGNORECASE`.
2. Garantiza que todo método nuevo en `CoachingRepository` ejecute `db.commit()` explícitamente.

## Criterios de aceptación
1. La memoria conversacional (`emotional_state`, `key_points`, turnos) persiste entre llamadas `init` -> `continue` -> `init`.
2. `apply_bias_guard` detecta y reemplaza frases sesgadas en mayúsculas/minúsculas.
3. `/fatigue-events` responde en `es` o `en` según `request.language`.
