# AGENTS.md — `kronlearn-evaluation-service`

## Responsabilidad del Servicio
Ejecuta el motor de evaluación por rúbricas dinámicas (`EvaluationAndAdaptationSignal`), gestiona apelaciones humanas (GDPR Art. 22) y revisiones entre pares persistentes, genera preguntas formativas agnósticas al tema y gestiona debates comunitarios (`/api/v1/forum/*`).

## Restricciones y Convenciones
- **Transparencia IA**: No exponer `target_agent`, nombres internos ni número de agentes al usuario final.
- **LLM agnóstico y respaldo determinista**: Usar `get_llm_gateway()` (`kronlearn_shared.ai`) con variables `LLM_*`. Si falla el LLM, `EvaluationAIService._deterministic_eval` y el fallback de `generate_questions` deben producir salidas válidas sin fallar.
- **Integridad de propiedad y RBAC**: `EvaluationRecord.id` debe coincidir con `signal.evaluation_id`; validar propiedad en `POST /appeal`, bloquear auto-revisión en `POST /peer-review` y restringir `PATCH /appeals/{id}` y `POST /forum/prompts` a `admin`, `instructor` o `reviewer`.
- **Cero SQL cross-DB**: `DebateAnswerRecord` almacena `author_name` directamente desde el JWT; prohibido consultar tablas de `auth`.

## Protocolo de Trabajo
1. Revisar `docs/TECHNICAL.md` y `docs/QUALITY_GATES.md` antes de editar rúbricas o endpoints.
2. Validar con `PYTHONPATH="backend/kronlearn-evaluation-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-evaluation-service/tests -v`.
