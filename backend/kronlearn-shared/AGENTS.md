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
2. Ejecutar `python -m pytest backend/kronlearn-shared/tests -v` tras cada cambio.
3. Si se modifica un contrato (`LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal`), verificar que los servicios consumidores sigan pasando sus suites `pytest`.
4. Cumplir todos los criterios en `docs/QUALITY_GATES.md`.
