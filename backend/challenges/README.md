# `challenges`

Microservicio de **Retos Colaborativos entre Pares** de **KronLearn** (puerto `8030`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8030
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `KRONIAM_SERVICE_CLIENT_ID`, `KRONIAM_SERVICE_CLIENT_SECRET`, `CORS_ALLOW_ORIGINS`
- `NOTIFICATIONS_URL`, `PROFILE_URL`, `LEVELS_URL`, `GAMIFICATION_URL`, `INTERNAL_API_KEYS`, `PII_PSEUDONYM_SALT`

## Pruebas

```bash
PYTHONPATH="backend/challenges;backend/shared;db" python -m pytest backend/challenges/app/tests -v
```
