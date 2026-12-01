# Documentación Técnica — `kronlearn-gamification-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health` | Pública | Estado del servicio |
| `GET` | `/api/v1/gamification/points/me` | JWT | Puntos acumulados del usuario |
| `POST` | `/api/v1/gamification/points/add` | JWT (`admin`) | Ajuste administrativo de puntos |
| `POST` | `/api/v1/gamification/points/add-internal` | `X-API-KEY` | Otorgamiento de puntos desde otros servicios |
| `GET` | `/api/v1/gamification/ranking` (alias `/ranking/admin`) | JWT | Top usuarios por puntaje |

## Modelos de Datos (`app/models/base_model.py`)
- `UserPoints` (`user_points`: `user_ref`, `total_points`, `last_updated`)
