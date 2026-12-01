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
