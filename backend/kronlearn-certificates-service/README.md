# `kronlearn-certificates-service`

Microservicio de **Emisión, Verificación Pública y Descarga PDF/HTML de Certificados** de **KronLearn** (puerto `8008`, WeasyPrint + Jinja2).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8008
```

## Variables de Entorno
- `APP_BASE_URL` (`http://localhost:8008`), `DATABASE_URL` (o `POSTGRES_*` con fallback SQLite)
- `JWT_PUBLIC_KEY_PATH`, `JWT_ALG` (`RS256`)

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-certificates-service python -m pytest backend/kronlearn-certificates-service/tests -v
```
