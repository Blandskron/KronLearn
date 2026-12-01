# `kronlearn-evaluation-service`

Microservicio de **Evaluación Adaptativa por Rúbricas, Generación Formativa y Debates Comunitarios** de **KronLearn** (puerto `8006`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8006
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `JWT_PUBLIC_KEY_PATH`, `CORS_ALLOW_ORIGINS`
- `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_TEMPERATURE`, `OPENAI_MAX_TOKENS`

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-evaluation-service python -m pytest backend/kronlearn-evaluation-service/tests -v
```
