# AGENTS.md — `kronlearn-evaluation-service`

## Responsabilidad del Servicio
Ejecuta el motor de evaluación por rúbricas dinámicas (`EvaluationAndAdaptationSignal`), genera preguntas formativas agnósticas al tema y gestiona debates comunitarios (`/api/v1/forum/*`).

## Restricciones y Convenciones
- **Transparencia IA**: No exponer nombres internos ni número de agentes al usuario final.
- **Respaldo determinista**: Si `OPENAI_API_KEY` está vacío o el LLM falla, `EvaluationAIService._deterministic_eval` debe producir una señal válida sin fallar.
- **Cero SQL cross-DB**: `DebateAnswerRecord` almacena `author_name` directamente desde el JWT; prohibido consultar tablas de `auth`.

## Protocolo de Trabajo
1. Revisar `docs/TECHNICAL.md` antes de editar rúbricas o endpoints.
2. Validar con `PYTHONPATH=backend/kronlearn-evaluation-service python -m pytest backend/kronlearn-evaluation-service/tests -v`.
