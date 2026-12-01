# Documentación Técnica — `kronlearn-shared`

## Módulos y Responsabilidades

| Módulo | Símbolos Clave | Responsabilidad |
|---|---|---|
| `kronlearn_shared.contracts.base` | `KronLearnBaseModel`, `ErrorResponse`, `HealthResponse`, `ReadyResponse` | Modelos base Pydantic v2 con `from_attributes=True` y respuestas estándar. |
| `kronlearn_shared.contracts.agents` | `LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal` | Contratos versionados (`1.0.0`) entre perfilamiento, currículo y evaluación. `RubricSpec` valida que la suma de pesos de criterios sea `~1.0`. |
| `kronlearn_shared.security.jwt` | `AuthUser`, `create_jwt_dependency`, `decode_rs256_token` | Validación RS256 con caché de clave pública en memoria y normalización de `sub`/`user_id`/`uid`. |
| `kronlearn_shared.security.api_key` | `APIKeyValidator` | Validación `X-API-KEY` en tiempo constante (`hmac.compare_digest`). |
| `kronlearn_shared.observability.health` | `create_health_router` | Expone `GET /health` y `GET /ready` (con `db_check_fn` opcional -> `503` si falla). |
| `kronlearn_shared.observability.tracing` | `CorrelationIdMiddleware`, `get_trace_id` | Propaga `X-Trace-ID` / `X-Correlation-ID` vía `ContextVar`. |
| `kronlearn_shared.observability.logging` | `configure_json_logging` | Logging estructurado JSON con `service`, `level` y `trace_id`. |
| `kronlearn_shared.orchestration.engine` | `AgentOrchestrator`, `AgentAdapters`, `AITraceEntry` | Bucle cerrado: `start_journey` y `evaluate_and_adapt` con trazabilidad. |
| `kronlearn_shared.orchestration.quality` | `validate_pedagogical_coherence`, `validate_rubric_quality` | Validadores automáticos de coherencia curricular y rúbricas. |
