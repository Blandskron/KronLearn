# `kronlearn-challenges-service`

Microservicio de **Retos Colaborativos entre Pares** de **KronLearn** (puerto `8030`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8030
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `JWT_PUBLIC_KEY_PATH`, `CORS_ALLOW_ORIGINS`
- `NOTIFICATIONS_URL`, `PROFILE_URL`, `LEVELS_URL`, `IA_CHALLENGES_TOKEN`

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-challenges-service python -m pytest backend/kronlearn-challenges-service/app/tests -v
```
