# `kronlearn-notifications-service`

Microservicio de **Notificaciones In-App** de **KronLearn** (puerto `8005`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8005
```

## Variables de Entorno (`.env.example`)
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`
- `JWT_PUBLIC_KEY_PATH`, `CORS_ALLOW_ORIGINS`
- `IA_COACHING_TOKEN`, `IA_EVALUATION_TOKEN`, `IA_CURRICULUM_TOKEN`, `IA_AUTH_TOKEN`, `IA_LEVELS_TOKEN`, `IA_CHALLENGES_TOKEN`

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-notifications-service python -m pytest backend/kronlearn-notifications-service/app/tests -v
```
