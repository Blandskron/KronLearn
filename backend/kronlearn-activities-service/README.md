# `kronlearn-activities-service`

Microservicio de **Actividades, Progreso Granular, Insignias, Glosario Contextual y Repaso Espaciado SM-2** de **KronLearn** (puerto `8004`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8004
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`: Cadena SQLAlchemy (`postgresql+psycopg://...`).
- `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET` (introspección RFC 7662; opcionales `KRONIAM_ALLOWED_ORGANIZATIONS` y `KRONIAM_ADMIN_SUBS`).
- `CORS_ALLOW_ORIGINS`: Orígenes permitidos separados por coma.
- `INTERNAL_API_KEYS` / `IA_ACTIVITIES_TOKEN`: Claves para autenticación inter-servicio (`X-API-KEY`) en endpoints administrativos y de sincronización en lote (`/batch`).
- `PROFILE_URL`, `GAMIFICATION_URL`, `LEVELS_URL`, `CERTIFICATES_URL`: URLs de servicios vecinos.

Rangos e insignias pertenecen a `kronlearn-gamification-service`: `progress-summary` lee el rango de `GET /gamification/points/me` y `achievements` lee `GET /gamification/badges/me` (si gamificación no responde, `tier_name` es `"No disponible"` y `degraded_services` incluye `gamification`). Al completar una actividad por primera vez se envía un `StudyEventContract` a `POST /gamification/streak/events` (cuenta para la racha, sin puntos), después de guardar el progreso y con reintentos seguros. Usa la entrada `activities:…` de `INTERNAL_API_KEYS` si existe.

## Ejemplo de Uso

```bash
curl -H "Authorization: Bearer <JWT>" http://localhost:8004/api/v1/activities/progress-summary
curl -H "Authorization: Bearer <JWT>" http://localhost:8004/api/v1/glossary/flashcards/due
```

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-activities-service;backend/kronlearn-shared;db python -m pytest backend/kronlearn-activities-service/tests -v
```
