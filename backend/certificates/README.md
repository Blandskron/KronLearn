# `certificates`

Microservicio de **Emisión, Verificación Pública y Descarga PDF/HTML de Certificados** de **KronLearn** (puerto `8008`, WeasyPrint + Jinja2).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8008
```

## Variables de Entorno
- `APP_BASE_URL` (`http://localhost:8008`), `DATABASE_URL` (o `POSTGRES_*` con fallback SQLite)
- `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `KRONIAM_SERVICE_CLIENT_ID`, `KRONIAM_SERVICE_CLIENT_SECRET`, `KRONIAM_ALLOWED_ORGANIZATIONS`, `KRONIAM_ADMIN_SUBS`, `INTERNAL_API_KEYS`

## Pruebas

```bash
PYTHONPATH="backend/certificates;backend/shared;db" python -m pytest backend/certificates/tests -v
```
