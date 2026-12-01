# Documentación Técnica — `kronlearn-coaching-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad |
| `POST` | `/api/v1/chat/init` | JWT | Inicia o retoma sesión conversacional con memoria persistida |
| `POST` | `/api/v1/chat/continue` | JWT | Continúa diálogo, extrae emoción y `key_points` |
| `POST` | `/api/v1/coaching/coach` | JWT | Recomendación breve de enfoque en el tema |
| `POST` | `/api/v1/coaching/feedback` | JWT | Registra feedback de módulo con `apply_bias_guard` |
| `GET` | `/api/v1/coaching/feedback/{module_id}` | JWT | Obtiene último feedback del módulo |
| `POST` | `/api/v1/coaching/fatigue-events` | JWT | Evalúa fatiga y sugiere pausas según `minutes_active` / `error_streak` |

## Modelos de Datos (`app/models/coaching.py`)
- `CoachingUserContext` (`coaching_user_context`)
- `CoachingConversationTurn` (`coaching_conversation_turns`)
- `CoachingInteraction` (`coaching_interactions`)
