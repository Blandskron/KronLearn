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

## Modelos de Datos (`app/models/profile.py`)
- `LearnerProfileRecord` (`learner_profiles`)
- `DiagnosticScenarioRecord` (`diagnostic_scenarios`)
- `OutboxEventRecord` (`outbox_events`)
