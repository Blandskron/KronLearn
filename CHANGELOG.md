# Registro de Cambios (`CHANGELOG.md`)

## [1.1.0] — Estandarización KronForge, BD Independiente y Privacidad
### Arquitectura de Datos e IA
- **Base de datos independiente (`db/`)**: Esquema unificado consolidado con **33 tablas** y 6 migraciones Alembic reversibles (`0001` a `0006`), CLI `db_manager.py` (`install`, `rollback`, `status`, `export-sql`), SQL completo (`db/sql/schema_up.sql`, `schema_down.sql`) y job de retención `retention_manager.py`.
- **Gateway LLM Agnóstico (`kronlearn-shared`)**: Implementado `LLMGateway` vía `httpx` para **Groq**, **Ollama** local open-weight, **Gemini**, **OpenAI-compatible** y `DeterministicFallbackProvider`, con reintentos, fallback automático y validación Pydantic v2.

### Privacidad, Cumplimiento y Open Source (MIT)
- **Licenciamiento Open Source**: Licencia **MIT** (`@Blandskron`), encabezados SPDX MIT y estandarización **KronForge v3.5.0** (`Score 100/100`, CI/CD en `.github/workflows/kronlearn-ci.yml`).
- **Controles de Privacidad**: `consent_records` (ISO/IEC TS 27560:2023), endpoints `/api/v1/privacy/*`, portabilidad y supresión ARCO/ARCOP (`dsar_requests`, `/auth/me/export/`, `DELETE /auth/me/`), `PIIRedactor` y modo `strict-local` en `LLMGateway`, *age-gate* para menores, transparencia IA (EU AI Act Art. 50) + revisión humana (GDPR Art. 22), `FieldEncryptor` / `pseudonymize_ref`, `privacy_audit_logs` y eliminación de JWT/PII en `localStorage`.

## [1.0.0] — Lanzamiento Inicial de KronLearn
### Características Principales
- **Ecosistema Modular**: 11 microservicios backend (`backend/`), paquete compartido (`backend/kronlearn-shared`), aplicación web Angular 20 (`frontend/kronlearn-app`), gobernanza de datos con Alembic (`db/`) y orquestación de despliegue (`deploy/docker-compose.yml`).
- **Aprendizaje Universal Adaptativo**: Perfilamiento cognitivo agnóstico a la temática, diseño curricular dinámico con rúbricas, evaluación continua por criterios, acompañamiento emocional con filtro ético y certificación digital PDF/HTML.
- **Seguridad y Observabilidad**: Autenticación JWT asimétrica RS256, validación `X-API-KEY` en tiempo constante (`hmac.compare_digest`), CORS estricto, endpoints `/health` y `/ready`, logging JSON y trazabilidad `X-Trace-ID`.
