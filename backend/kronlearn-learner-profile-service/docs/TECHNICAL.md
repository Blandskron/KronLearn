# Documentación Técnica — `kronlearn-learner-profile-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad |
| `POST` | `/api/v1/profile/init` | JWT | Inicializa perfil universal y genera escenarios diagnósticos |
| `POST` | `/api/v1/profile/answers` | JWT | Evalúa respuestas diagnósticas, actualiza `LearnerProfile` y emite evento Outbox |
| `GET` | `/api/v1/profile/me` | JWT | Obtiene `LearnerProfile` vigente del usuario |
| `PATCH` | `/api/v1/profile/update-from-ia` | `X-API-KEY` | Actualiza perfil desde señales adaptativas |
| `GET` | `/api/v1/profile/outbox/pending` | `X-API-KEY` | Lista eventos Outbox pendientes |
| `GET` | `/api/v1/privacy/notice` | Pública | Aviso de privacidad vigente |
| `POST`/`GET` | `/api/v1/privacy/consents`, `POST /consents/revoke` | JWT | Consentimientos granulares |
| `GET` | `/api/v1/privacy/export` | JWT | Exportación ARCO: perfil propio + una sección por servicio (`services`: gamification, curriculum, evaluation, coaching, activities, learning-paths, notifications); los que no respondan van en `unavailable_services` y el DSAR queda `partial` |
| `GET` | `/api/v1/privacy/dsar` | JWT | Solicitudes ARCO del usuario |
| `DELETE` | `/api/v1/privacy/me` | JWT | Supresión en cascada. Respuesta `{status: erased\|partial, dsar_id, deleted_profile, services: {nombre: erased\|pending}, outbox_event}` |
| `POST` | `/api/v1/privacy/internal/erasure/retry?limit=50` | `X-API-KEY` | Reintenta los servicios pendientes de eventos `privacy.user_erasure_requested` y completa el DSAR cuando no queda ninguno |

## Orquestación de privacidad (`app/services/privacy_orchestrator.py`)
- Destinos: gamification, curriculum, evaluation, coaching, activities, learning-paths y notifications (export + supresión), y challenges y certificates (supresión). Se llaman en paralelo con la entrada `profile:…` de `INTERNAL_API_KEYS`; sin ella todos quedan como fallidos.
- La supresión reintenta una vez los errores transitorios (todos los destinos son idempotentes). Un destino que falla no bloquea a los demás: el perfil local se borra igual y el evento outbox guarda `pending_services`.
- `ai_traces` y `user_course_progress` tienen `user_ref` pero ningún servicio las escribe ni las borra; `ai_traces` se purga por antigüedad con `retention_manager.py`.
- Configuración: `GAMIFICATION_URL`, `CURRICULUM_URL`, `EVALUATION_URL`, `CHALLENGES_URL`, `CERTIFICATES_URL`, `COACHING_URL`, `ACTIVITIES_URL`, `LEARNING_PATHS_URL`, `NOTIFICATIONS_URL` (nombres del `docker-compose`) y `PRIVACY_HTTP_TIMEOUT_SECONDS` (10).

## Modelos de Datos (`app/models/profile.py`)
- `LearnerProfileRecord` (`learner_profiles`)
- `DiagnosticScenarioRecord` (`diagnostic_scenarios`)
- `OutboxEventRecord` (`outbox_events`)
