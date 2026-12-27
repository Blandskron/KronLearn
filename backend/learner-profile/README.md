# `learner-profile`

Microservicio de **Perfilamiento y Diagnóstico Cognitivo Universal** de **KronLearn** (puerto `8001`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8001
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `CORS_ALLOW_ORIGINS`, `INTERNAL_API_KEYS`
- `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_TEMPERATURE`, `OPENAI_MAX_TOKENS`

## Pruebas

```bash
PYTHONPATH=backend/learner-profile python -m pytest backend/learner-profile/tests -v
```
