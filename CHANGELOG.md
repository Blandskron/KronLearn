# Registro de Cambios (`CHANGELOG.md`)

## [1.2.0] — Hardening Integral, UX/UI WCAG AA y Evolución E-Learning (Ciclos 0–5)
### Seguridad y Estabilidad
- **Hardening de Backend**: Protección contra manipulación de rúbricas/umbrales y prompt injection (`evaluation-service`), bloqueo de IDOR/auto-emisión/revocación en `certificates-service`, deduplicación de `question_id` y verificación de niveles bloqueados en `learning-paths-service`, actualización atómica de XP con idempotencia en `gamification-service`, validación de contraseñas y revocación de `OutstandingToken` en `auth-service`, verificación HMAC de consentimiento parental y cifrado `FieldEncryptor` en `learner-profile-service`.
- **Estandarización y Observabilidad**: `LLMGateway` con `deque` acotado, `x-goog-api-key` en header y HKDF en `kronlearn-shared`; CORS estricto, JSON logging y `/ready` con `db_check_fn` en todos los servicios.
- **Sesión y Flujos E2E**: Restauración de sesión vía cookies `HttpOnly` en `AuthGuard`/`errorInterceptor`, `EvaluatePage` conectada a rúbrica real, `AiCourseGeneratorComponent` directo para usuarios existentes y `GlobalErrorHandler` + endurecimiento CSP/CORS en Nginx.

### UX/UI y Nuevas Funcionalidades
- **Interfaz y Accesibilidad**: `TopbarComponent` unificado con iconos Lucide y conteo de no leídas, `DashboardPage` con métricas reales sin exposición de topología interna, confirmación en borrado de cuenta, y selección por clic/teclado en actividades.
- **Ecosistema E-Learning Avanzado**: Landing pública (`/`), notas Markdown persistentes por nivel con exportación `.md`, módulo de Repaso Espaciado SM-2 (`/entrenamiento/flashcards`), rachas diarias con *streak freeze*, portafolio público SSR (`/u/:handle`), Sandbox interactivo en Workspace, duelos 1v1 con ligas semanales anonimizadas, Estudio de Creación Asistida en `/admin` y analítica de competencias / peer review.
- **Despliegue 1-Comando**: `docker compose --env-file .env -f deploy/docker-compose.yml up --build -d` con aprovisionamiento automático de `admin_kron` (`ensure_superuser`).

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
