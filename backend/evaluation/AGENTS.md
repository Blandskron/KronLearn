# AGENTS.md — `evaluation`

## Responsabilidad del Servicio
Ejecuta el motor de evaluación por rúbricas dinámicas (`EvaluationAndAdaptationSignal`), gestiona apelaciones humanas (GDPR Art. 22) y revisiones entre pares persistentes, genera preguntas formativas agnósticas al tema y gestiona debates comunitarios (`/api/v1/forum/*`).

## Restricciones y Convenciones
- **Transparencia IA**: No exponer `target_agent`, nombres internos ni número de agentes al usuario final.
- **LLM agnóstico y respaldo determinista**: Usar `get_llm_gateway()` (`kronlearn_shared.ai`) con variables `LLM_*`. Si falla el LLM, `EvaluationAIService._deterministic_eval` y el fallback de `generate_questions` deben producir salidas válidas sin fallar.
- **Integridad de propiedad y RBAC**: `EvaluationRecord.id` debe coincidir con `signal.evaluation_id`; validar propiedad en `POST /appeal`, bloquear auto-revisión en `POST /peer-review` y restringir `PATCH /appeals/{id}` y `POST /forum/prompts` a `admin`, `instructor` o `reviewer`.
- **Cero SQL cross-DB**: `DebateAnswerRecord` almacena `author_name` directamente desde el token KronIAM (`AuthUser`); prohibido consultar tablas ajenas de identidad.

## Protocolo de Trabajo
1. Revisar `docs/TECHNICAL.md` y los criterios de aceptación de este documento antes de editar rúbricas o endpoints.
2. Validar con `PYTHONPATH="backend/evaluation;backend/shared;db" python -m pytest backend/evaluation/tests -v`.

## Al modificar el módulo
1. Las evaluaciones deben calcular `overall_score` ponderado por `criterion.weight` de la rúbrica controlada por servidor y sincronizar `EvaluationRecord.id = signal.evaluation_id`.
2. Emite acciones de adaptación (`remedial_content`, `accelerate`, `change_modality`, `suggest_break`, `adjust_pace`) usando los destinos `profiling_engine`, `curriculum_engine` o `both` (excluyendo `target_agent` en respuestas públicas).
3. Usar `get_llm_gateway()` (`kronlearn_shared.ai`) configurado con variables `LLM_*` y mantener respaldo determinista completo.

## Criterios de aceptación
1. Toda evaluación retorna un `EvaluationAndAdaptationSignal` válido (sin exponer `target_agent`) con `EvaluationRecord.id == signal.evaluation_id`.
2. `POST /appeal` valida existencia (`404`) y propiedad (`403`); `PATCH /appeals/{id}` exige RBAC (`admin`, `instructor`, `reviewer`).
3. `POST /peer-review` persiste en `peer_reviews`, valida existencia (`404`) y bloquea auto-revisión (`403`).
4. `POST /api/v1/evaluation/internal/questions/generate` solo acepta la identidad de `QUESTION_GENERATION_ALLOWED_SERVICES` (`levels`); sin modelo o al vencer el tiempo responde `source=fallback` sin preguntas (nunca plantillas). La ruta pública `generate-level` se retiró (`404`).
5. `/api/v1/forum/*` requiere token Bearer de KronIAM (`401` sin credenciales), escapa comodines LIKE y protege moderación con RBAC.
6. Los endpoints DSAR (`/internal/privacy/*`) exigen cuenta de servicio KronIAM (`service.*`) o `X-API-KEY` y están bloqueados externamente en `nginx.conf`.
