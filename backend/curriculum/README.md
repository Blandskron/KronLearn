# `curriculum`

Microservicio de **Diseño Curricular Adaptativo, Rúbricas Dinámicas y Práctica Rápida** de **KronLearn** (puerto `8007`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8007
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `KRONIAM_SERVICE_CLIENT_ID`, `KRONIAM_SERVICE_CLIENT_SECRET`, `CORS_ALLOW_ORIGINS`
- `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_FALLBACK_CHAIN`, `LLM_PRIVACY_MODE`, `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`
- `GROQ_API_KEY`, `OLLAMA_BASE_URL`
- `LEVELS_URL`, `PROFILE_URL`, `INTERNAL_API_KEYS`

## Pruebas

```bash
PYTHONPATH="backend/curriculum;backend/shared;db" python -m pytest backend/curriculum/tests -v
```
