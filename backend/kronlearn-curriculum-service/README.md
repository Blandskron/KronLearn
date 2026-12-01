# `kronlearn-curriculum-service`

Microservicio de **Diseño Curricular Adaptativo, Rúbricas Dinámicas y Práctica Rápida** de **KronLearn** (puerto `8007`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8007
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `JWT_PUBLIC_KEY_PATH`, `CORS_ALLOW_ORIGINS`
- `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_TEMPERATURE`, `OPENAI_MAX_TOKENS`
- `LEVELS_URL`, `IA_CURRICULUM_TOKEN`

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-curriculum-service python -m pytest backend/kronlearn-curriculum-service/tests -v
```
