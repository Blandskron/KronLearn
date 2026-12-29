# `activities`

Microservicio de **Actividades, Progreso Granular, Insignias, Glosario Contextual y Repaso Espaciado SM-2** de **KronLearn** (puerto `8004`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8004
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`: Cadena SQLAlchemy (`postgresql+psycopg://...`).
- `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `KRONIAM_SERVICE_CLIENT_ID`, `KRONIAM_SERVICE_CLIENT_SECRET` (introspección RFC 7662 y cuenta de servicio `svc-activities`; opcionales `KRONIAM_ALLOWED_ORGANIZATIONS` y `KRONIAM_ADMIN_SUBS`).
- `CORS_ALLOW_ORIGINS`: Orígenes permitidos separados por coma.
- `INTERNAL_API_KEYS`: Respaldo compatible (`X-API-KEY`) para llamadas internas y de sincronización en lote (`/batch`).
- `PROFILE_URL`, `GAMIFICATION_URL`, `LEVELS_URL`, `CERTIFICATES_URL`: URLs de servicios vecinos.

Rangos e insignias pertenecen a `gamification`: `progress-summary` lee el rango de `GET /gamification/points/me` y `achievements` lee `GET /gamification/badges/me` (si gamificación no responde, `tier_name` es `"No disponible"` y `degraded_services` incluye `gamification`). Al completar una actividad por primera vez se envía un `StudyEventContract` a `POST /gamification/streak/events` (cuenta para la racha, sin puntos), después de guardar el progreso y con reintentos seguros, autenticando con `svc-activities` (`client_credentials`) o la entrada `activities:…` de `INTERNAL_API_KEYS`.

## Ejemplo de Uso

```bash
curl -H "Authorization: Bearer <TOKEN_KRONIAM>" http://localhost:8004/api/v1/activities/progress-summary
curl -H "Authorization: Bearer <TOKEN_KRONIAM>" http://localhost:8004/api/v1/glossary/flashcards/due
```

## Pruebas

```bash
PYTHONPATH=backend/activities;backend/shared;db python -m pytest backend/activities/tests -v
```
