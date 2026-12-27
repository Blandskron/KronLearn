# `kronlearn-notifications-service`

Microservicio de **Notificaciones In-App** de **KronLearn** (puerto `8005`). Guarda los avisos que envían otros servicios y se los muestra a su destinatario.

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8005
```

## Variables de Entorno (`.env.example`)
- `APP_ENV` (`dev`/`prod`): en producción apaga `/docs` y exige `INTERNAL_API_KEYS`.
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`
- `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `CORS_ALLOW_ORIGINS`
- `INTERNAL_API_KEYS`: una entrada `servicio:secreto` por emisor (`gamification:…`, `challenges:…`) y la de `profile:…` para los derechos ARCO. Los tokens `IA_*_TOKEN` ya no se aceptan.
- `METRICS_TOKEN`: si se define, `GET /metrics` exige `Authorization: Bearer <token>`.

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-notifications-service python -m pytest backend/kronlearn-notifications-service/app/tests -v
# Idempotencia concurrente e índice en PostgreSQL (base desechable):
KRONLEARN_TEST_POSTGRES_URL=postgresql+psycopg://postgres:postgres@localhost:5432/kl_test \
  PYTHONPATH=backend/kronlearn-notifications-service python -m pytest backend/kronlearn-notifications-service/app/tests/test_postgres_idempotency.py -v
```
