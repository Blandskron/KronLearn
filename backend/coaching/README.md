# `coaching`

Microservicio de **Acompañamiento Conversacional, Bienestar Emocional, Feedback y Detección de Fatiga** de **KronLearn** (puerto `8020`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8020
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `KRONIAM_SERVICE_CLIENT_ID`, `KRONIAM_SERVICE_CLIENT_SECRET`, `INTERNAL_API_KEYS`, `PROFILE_URL`, `CORS_ALLOW_ORIGINS`
- `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_FALLBACK_CHAIN`, `LLM_PRIVACY_MODE`, `GROQ_API_KEY`, `OLLAMA_BASE_URL`

## Pruebas

```bash
PYTHONPATH="backend/coaching;backend/shared;db" python -m pytest backend/coaching/tests -v
```
