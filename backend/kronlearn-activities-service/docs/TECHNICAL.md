# Documentación Técnica — `kronlearn-activities-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health` | Pública | Estado básico del servicio |
| `GET` | `/ready` | Pública | Verificación de conectividad DB (`SELECT 1`) |
| `GET` | `/api/v1/activities/progress-summary` | JWT | Resumen consolidado (perfil, puntos, niveles, tier) |
| `GET` | `/api/v1/activities/achievements` | JWT | Lista logros y certificados emitidos |
| `POST` | `/api/v1/activities/achievements/{level}/issue` | JWT | Emite certificado al alcanzar el puntaje requerido |
| `POST` | `/api/v1/activities/` | JWT | Crea una actividad |
| `GET` | `/api/v1/activities/{activity_id}` | JWT | Detalle de actividad |
| `POST` | `/api/v1/activities/{activity_id}/progress` | JWT | Registra/actualiza progreso (`progress_ratio`, `artifacts`, `notes`) |
| `POST` | `/api/v1/glossary/` | JWT | Agrega término al glosario |
| `GET` | `/api/v1/glossary/tree` | JWT | Árbol de términos agrupados por tema (alias `/glosario/tree`) |
| `GET` | `/api/v1/glossary/{topic}` | JWT | Términos de un tema específico (alias `/glosario/{topic}`) |

## Modelos de Datos (`app/models/activity.py`)
- `Activity` (`course_activities`)
- `UserActivityProgress` (`user_activity_progress`, `uq_user_activity_progress`)
- `GlossaryTerm` (`glossary_terms`)
