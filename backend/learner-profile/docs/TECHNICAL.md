# Documentación Técnica — `learner-profile` (3.0.0)

Dos responsabilidades: **perfilar al estudiante** (onboarding con diagnóstico) y **gobernar la privacidad** del ecosistema (aviso, consentimientos, auditoría y derechos ARCO en cascada).

## Endpoints

Errores con el contrato compartido `ErrorResponse`; los de dominio llevan `detail.code`.

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready`, `/metrics` | Pública (`/metrics` con `METRICS_TOKEN` si se define; nginx no lo expone) | Observabilidad |
| `POST` | `/api/v1/profile/init?restart=` | KronIAM Bearer | Crea el perfil (`draft`) y 3 escenarios. 403 `consent_required` sin consentimiento de perfilamiento; 403 `minimum_age` bajo `MIN_AGE`; 409 `profile_exists` si ya está diagnosticado y no se pide `restart=true`; 429 sobre `RATE_LIMIT_PROFILE_INIT_PER_HOUR` |
| `GET` | `/api/v1/profile/me/diagnostic` | KronIAM Bearer | Escenarios pendientes para retomar el diagnóstico (vacío si ya está respondido) |
| `POST` | `/api/v1/profile/answers` | KronIAM Bearer | Responde cada escenario una vez (422 `incomplete_diagnostic`); pasa a `diagnosed` (409 `already_diagnosed` si ya lo estaba) |
| `GET` | `/api/v1/profile/me` | KronIAM Bearer | `LearnerProfile` 1.1 con `status`; sin edad exacta (`age` siempre `null`, solo `age_band`) |
| `GET` | `/api/v1/profile/me/summary` | KronIAM Bearer | `ProfileSummaryContract` (tema, idioma, nivel, ritmo, estado) para activities y challenges |
| `PATCH` | `/api/v1/profile/me` | KronIAM Bearer | Rectificación ARCO sin repetir el diagnóstico (campos desconocidos → 422) |
| `GET` | `/api/v1/privacy/notice` | Pública | Aviso versionado (`POLICY_VERSION`), responsable configurable y propósitos con descripción |
| `POST` | `/api/v1/privacy/consents` | KronIAM Bearer | Otorga un propósito del catálogo para la versión vigente: 201 nuevo, 200 si ya estaba, 409 `policy_outdated`, 422 propósito desconocido |
| `GET` | `/api/v1/privacy/consents`, `/consents/status` | KronIAM Bearer | Historial y propósitos vigentes |
| `POST` | `/api/v1/privacy/consents/revoke` | KronIAM Bearer | Revoca (404 `consent_not_found` si no había) |
| `GET` | `/api/v1/privacy/internal/consents/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` de `CONSENT_STATUS_ALLOWED_SERVICES` | `ConsentStatusContract` para `ConsentChecker` |
| `GET` | `/api/v1/privacy/export` | KronIAM Bearer | Portabilidad: perfil (nombre y país descifrados), consentimientos, solicitudes y una sección por servicio. Límite `RATE_LIMIT_EXPORT_PER_HOUR` |
| `GET` | `/api/v1/privacy/dsar` | KronIAM Bearer | Solicitudes ARCO del usuario |
| `DELETE` | `/api/v1/privacy/me` | KronIAM Bearer | Supresión en cascada en 9 servicios; borra perfil, escenarios y eventos de outbox con datos del usuario |
| `POST` | `/api/v1/privacy/internal/erasure/retry` | KronIAM Bearer (`service.*`) o `X-API-KEY` de `ERASURE_RETRY_ALLOWED_SERVICES` | Reintenta supresiones parciales |

Retirados en 3.0.0 (sin consumidores): `PATCH /profile/update-from-ia`, `GET /profile/outbox/pending`, `POST /profile/outbox/{id}/ack`.

## Reglas
- **Consentimiento:** catálogo cerrado `ConsentPurpose` (`educational_profiling` obligatorio; `ai_external_processing` y `affective_coaching` opcionales). Un consentimiento vale para la versión del aviso con que se otorgó; la evidencia incluye un hash del texto del aviso.
- **IA externa:** sin `ai_external_processing`, el diagnóstico usa solo proveedores locales o el determinista (`privacy_mode="strict-local"`). curriculum y coaching aplican la misma regla con `kronlearn_shared.privacy.ConsentChecker`.
- **Edad:** obligatoria para aplicar `MIN_AGE` (14 por defecto); se guarda solo `age_band`.
- **Estado:** `draft` → `diagnosed`. La regla "perfil completo" es `status == "diagnosed"` en todo el ecosistema.
- **Nombre y país** cifrados con `PII_ENCRYPTION_KEY`; la auditoría (`privacy_audit_logs`) guarda el actor seudonimizado con `PII_PSEUDONYM_SALT`.

## Orquestación de privacidad (`app/services/privacy_orchestrator.py`)
- Destinos: gamification, curriculum, evaluation, coaching, activities, learning-paths y notifications (export + supresión), y challenges y certificates (supresión), en paralelo autenticando con `svc-profile` (`service.profile`) o respaldo `profile:…` de `INTERNAL_API_KEYS`.
- Un destino que falla no bloquea a los demás; el evento `privacy.user_erasure_requested` guarda `pending_services` para el reintento.
- Toda tabla con `user_ref` tiene un servicio dueño en la cascada (las huérfanas `ai_traces` y `user_course_progress` se retiraron en `0016`).

## Configuración
`APP_ENV` (acepta `ENV` una versión), `KRONIAM_SERVICE_CLIENT_ID`/`SECRET` o `INTERNAL_API_KEYS`, `PII_ENCRYPTION_KEY`, `PII_PSEUDONYM_SALT` (obligatorias en producción), `MIN_AGE`, `PRIVACY_CONTROLLER_NAME`, `PRIVACY_CONTACT_EMAIL`, `CONSENT_STATUS_ALLOWED_SERVICES`, `ERASURE_RETRY_ALLOWED_SERVICES`, `RATE_LIMIT_PROFILE_INIT_PER_HOUR` (5), `RATE_LIMIT_PROFILE_WRITES_PER_MINUTE` (30), `RATE_LIMIT_EXPORT_PER_HOUR` (3), `METRICS_TOKEN`, URLs de la cascada y `LLM_*`.

## Métricas
`kronlearn_profile_started_total{llm_mode,restart}`, `kronlearn_profile_diagnosed_total`, `kronlearn_profile_rectified_total`, `kronlearn_profile_consent_changes_total{purpose,action}`, `kronlearn_profile_dsar_requests_total{request_type,status}`. El cociente entre iniciados y diagnosticados es el embudo del onboarding.

## Modelos de Datos (`app/models/profile.py`)
- `LearnerProfileRecord` (`learner_profiles`, con `status` desde la migración `0015`)
- `DiagnosticScenarioRecord` (`diagnostic_scenarios`)
- `OutboxEventRecord` (`outbox_events`, solo eventos `privacy.*`)
- `ConsentRecord` (`consent_records`), `DSARRequestRecord` (`dsar_requests`), `PrivacyAuditLogRecord` (`privacy_audit_logs`)
