# `gamification`

Microservicio de **Puntos, Ledger, Ranking, Rangos, Insignias y Rachas** de **KronLearn** (puerto `8002`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8002
```

## Variables de Entorno
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`
- `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `KRONIAM_SERVICE_CLIENT_ID`, `KRONIAM_SERVICE_CLIENT_SECRET`, `INTERNAL_API_KEYS`, `PII_PSEUDONYM_SALT`, `CORS_ALLOW_ORIGINS`
- `APP_ENV` (`dev` por defecto; en `prod` exige `PII_PSEUDONYM_SALT` y credenciales de servicio KronIAM o `INTERNAL_API_KEYS`)
- `ADMIN_ADJUSTMENT_LIMIT` (límite por ajuste administrativo, `5000` por defecto)

## Pruebas

```bash
PYTHONPATH="backend/gamification;backend/shared;db" python -m pytest backend/gamification/tests -v
```
