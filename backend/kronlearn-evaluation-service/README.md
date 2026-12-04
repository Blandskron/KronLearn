# `kronlearn-evaluation-service`

Microservicio de **Evaluación Adaptativa por Rúbricas, Apelaciones Humanas (GDPR Art. 22), Revisión entre Pares, Generación Formativa y Debates Comunitarios** de **KronLearn** (puerto `8006`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8006
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `JWT_PUBLIC_KEY_PATH`, `CORS_ALLOW_ORIGINS`
- `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_FALLBACK_CHAIN`, `LLM_PRIVACY_MODE`, `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`
- `GROQ_API_KEY`, `OLLAMA_BASE_URL`
- `INTERNAL_API_KEYS`, `IA_EVALUATION_TOKEN`

## Pruebas

```bash
PYTHONPATH="backend/kronlearn-evaluation-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-evaluation-service/tests -v
```
