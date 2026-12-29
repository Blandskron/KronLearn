# `notifications`

Microservicio de **Notificaciones In-App** de **KronLearn** (puerto `8005`). Guarda los avisos que envían otros servicios y se los muestra a su destinatario.

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8005
```

## Variables de Entorno (`.env.example`)
- `APP_ENV` (`dev`/`prod`): en producción apaga `/docs` y exige introspección KronIAM o `INTERNAL_API_KEYS`.
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`
- `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `CORS_ALLOW_ORIGINS`
- `INTERNAL_API_KEYS`: respaldo compatible (`servicio:secreto`) por emisor (`gamification:…`, `challenges:…`, `levels:…`) y `profile:…` para los derechos ARCO (los emisores modernos usan cuentas de servicio KronIAM `svc-*`; los tokens `IA_*_TOKEN` ya no se aceptan).
- `METRICS_TOKEN`: si se define, `GET /metrics` exige `Authorization: Bearer <token>`.

## Pruebas

```bash
PYTHONPATH="backend/notifications;backend/shared;db" python -m pytest backend/notifications/app/tests -v
# Idempotencia concurrente e índice en PostgreSQL (base desechable):
KRONLEARN_TEST_POSTGRES_URL=postgresql+psycopg://postgres:postgres@localhost:5432/kl_test \
  PYTHONPATH="backend/notifications;backend/shared;db" python -m pytest backend/notifications/app/tests/test_postgres_idempotency.py -v
```
