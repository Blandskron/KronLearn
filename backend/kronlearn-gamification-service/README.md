# `kronlearn-gamification-service`

Microservicio de **Puntos y Ranking** de **KronLearn** (puerto `8002`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8002
```

## Variables de Entorno
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`
- `PUBLIC_KEY_PATH`, `INTERNAL_API_KEYS`, `CORS_ALLOW_ORIGINS`

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-gamification-service python -m pytest backend/kronlearn-gamification-service/tests -v
```
