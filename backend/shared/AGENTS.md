# AGENTS.md — `kronlearn-shared`

## Rol del Componente
`kronlearn-shared` es la biblioteca central de contratos, seguridad, observabilidad y orquestación de **KronLearn**. Cualquier cambio aquí impacta a los 10 servicios FastAPI del ecosistema.

## Convenciones y Restricciones
- **Compatibilidad hacia atrás**: Todo contrato en `kronlearn_shared/contracts/` debe mantener `schema_version` y campos opcionales con valores por defecto al evolucionar.
- **Seguridad estricta**:
  - Nunca aceptar `"*"` en `build_cors_config(..., allow_credentials=True)`.
  - `APIKeyValidator` debe usar siempre comparación en tiempo constante (`hmac.compare_digest`) y rechazar listas vacías (`503`).
  - Las entradas de `INTERNAL_API_KEYS` son opacas y se envían completas; el prefijo `servicio:` solo identifica al emisor. No exigir el prefijo (rompería despliegues existentes).
  - `InternalServiceClient.post_json(retries=...)` solo en peticiones idempotentes (con `idempotency_key`).
- **Transparencia de IA**: Los contratos y el orquestador usan identificadores funcionales (`profiling_engine`, `curriculum_engine`, `evaluation_engine`), nunca nombres propios ni topologías fijas visibles al usuario.

## Protocolo de Trabajo para Agentes
1. Leer `docs/TECHNICAL.md` antes de modificar contratos o middlewares.
2. Ejecutar `python -m pytest backend/shared/tests -v` tras cada cambio.
3. Si se modifica un contrato (`LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal`), verificar que los servicios consumidores sigan pasando sus suites `pytest`.
4. Cumplir todos los criterios de aceptación de este documento.

## Al modificar el módulo
Cuando necesites añadir campos o capacidades a `LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal` o `AgentOrchestrator`.

1. **Añadir cambios compatibles**: Todo campo nuevo en `kronlearn_shared/contracts/agents.py` debe tener valor por defecto (`default=...` o `default_factory=...`) para no romper deserialización en servicios existentes.
2. **Mantener transparencia de IA**: Usa identificadores funcionales (`profiling_engine`, `curriculum_engine`, `evaluation_engine`) en `RecommendedAdaptation.target_agent` o metadatos de traza.
3. **Actualizar validadores**: Si la regla pedagógica cambia, actualiza `kronlearn_shared/orchestration/quality.py`.

## Criterios de aceptación
1. **Validación de esquemas**: `RubricSpec` debe rechazar pesos cuya suma difiera de `1.0` en más de `0.05`.
2. **Seguridad**:
   - `introspect_kroniam_token` / `create_kroniam_dependency` / `create_auth_dependency` deben retornar `401` ante tokens ausentes, inactivos, expirados, `token_type="refresh"`, de emisor/audiencia inválidos o de tipo `service`/`agent` en rutas humanas, acotar roles a `organization` (`allowed_organizations`) y fallar cerrado (`503`) si faltan credenciales de KronIAM.
   - `ServiceTokenProvider`, `extract_service_identity`, `verify_internal_caller`, `create_internal_service_dependency`, `resolve_internal_auth` y `aresolve_internal_auth` autentican llamadas inter-servicio con tokens `client_credentials` (`subject_type in {"service", "agent"}` y exactamente un rol `service.<nombre>`), rechazando tokens humanos en rutas internas (`401`) y manteniendo respaldo compatible a `X-API-KEY` (`INTERNAL_API_KEYS`).
   - `KronIAMMock` (`kronlearn_shared.security.testing`) provee simulación RFC 7662 y `POST /oauth/token` (`grant_type=client_credentials`) en memoria para pruebas unitarias sin dependencias RS256 ni `PyJWT`.
   - `APIKeyValidator` debe retornar `401` sin header, `403` con clave inválida y `503` si no hay claves configuradas.
   - `build_cors_config("*", allow_credentials=True)` debe lanzar `ValueError`.
   - `APIKeyValidator.verify_service` identifica al emisor por el prefijo `servicio:` y sigue aceptando entradas sin prefijo.
3. **Contratos de gamificación**: `PointsAwardContract` rechaza `points = 0`, fuera de ±10.000 o `source` desconocido.
   **Contratos de notificaciones**: `NotificationSendContract` rechaza payloads sin `message`, de más de 4 KB o con `user_ref` de terceros (`from_user`, `actor_ref`, ...), y `send_notification` reintenta solo avisos con `idempotency_key`.
4. **Errores estándar**: `install_error_handlers` responde `ErrorResponse` con `error_code` estable entre versiones de Python y sin filtrar detalles internos en `500`.
5. **Cliente HTTP**: `post_json` no reintenta por defecto y, con `retries`, reintenta solo errores transitorios.
6. **Orquestación**: El ciclo cerrado (`start_journey` + `evaluate_and_adapt`) debe pasar en las 4 temáticas del golden dataset (`test_orchestration_e2e.py`) con `schema_valid=True` y propagación íntegra de `trace_id`.
