# Documentación Técnica — `kronlearn-challenges-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health`, `/ready` | Pública | Observabilidad |
| `GET` | `/api/v1/challenges/available` | JWT | Cursos y tema del usuario para proponer retos |
| `POST` | `/api/v1/challenges/send` | JWT | Crea reto y notifica al destinatario |
| `PATCH` | `/api/v1/challenges/{challenge_id}/status` | JWT | Actualiza estado (solo participantes) |
| `GET` | `/api/v1/challenges/me` | JWT | Lista retos enviados o recibidos |

## Modelos de Datos (`app/models/challenge.py`)
- `Challenge` (`challenges`: `id`, `challenger_ref`, `challenged_ref`, `topic`, `course_id`, `level_id`, `message`, `status`)
