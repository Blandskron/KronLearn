# `kronlearn-coaching-service`

Microservicio de **Acompañamiento Conversacional, Bienestar Emocional, Feedback y Detección de Fatiga** de **KronLearn** (puerto `8020`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8020
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `CORS_ALLOW_ORIGINS`
- `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_TEMPERATURE`, `OPENAI_MAX_TOKENS`

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-coaching-service python -m pytest backend/kronlearn-coaching-service/tests -v
```
