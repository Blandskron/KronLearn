# Documentación Técnica — `coaching`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad |
| `POST` | `/api/v1/chat/init` | KronIAM Bearer | Inicia o retoma sesión conversacional con memoria persistida |
| `POST` | `/api/v1/chat/continue` | KronIAM Bearer | Continúa diálogo, extrae emoción y `key_points` |
| `POST` | `/api/v1/coaching/coach` | KronIAM Bearer | Recomendación breve de enfoque en el tema |
| `POST` | `/api/v1/coaching/feedback` | KronIAM Bearer | Registra feedback de módulo con `apply_bias_guard` |
| `GET` | `/api/v1/coaching/feedback/{module_id}` | KronIAM Bearer | Obtiene último feedback del módulo |
| `POST` | `/api/v1/coaching/fatigue-events` | KronIAM Bearer | Evalúa fatiga y sugiere pausas según `minutes_active` / `error_streak` |
| `GET` | `/api/v1/coaching/internal/privacy/export/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Exportación ARCO para learner-profile: contexto (incluye `emotional_state`, dato sensible), conversación e interacciones |
| `DELETE` | `/api/v1/coaching/internal/privacy/erasure/{user_ref}` | KronIAM Bearer (`service.*`) o `X-API-KEY` | Supresión ARCO en una transacción, idempotente: `{service, deleted: {tabla: filas}}` (contexto, turnos de conversación e interacciones) |

Consentimientos (vía `ConsentChecker` y `PROFILE_URL`, autenticando con `svc-coaching` o respaldo `INTERNAL_API_KEYS`): sin `affective_coaching` el chat no detecta ni guarda el estado emocional; sin `ai_external_processing` responde solo con modelos locales. Revocar se aplica en 60 s como máximo.

Los endpoints internos usan `kronlearn_shared.privacy.create_internal_privacy_router` y aceptan cuentas de servicio KronIAM (`service.*`) o `INTERNAL_API_KEYS` (un token de estudiante responde `401`). La configuración de KronIAM (`KRONIAM_*`) se lee en cada petición.

## Modelos de Datos (`app/models/coaching.py`)
- `CoachingUserContext` (`coaching_user_context`)
- `CoachingConversationTurn` (`coaching_conversation_turns`)
- `CoachingInteraction` (`coaching_interactions`)
