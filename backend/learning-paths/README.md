# `learning-paths`

Microservicio de **cursos, progresión, evaluación de niveles, catálogo de instructores y certificación** de **KronLearn** (puerto `8003`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../shared
uvicorn app.main:app --host 0.0.0.0 --port 8003
```

## Variables de Entorno
- `DATABASE_URL`, `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `KRONIAM_SERVICE_CLIENT_ID`, `KRONIAM_SERVICE_CLIENT_SECRET`, `CORS_ALLOW_ORIGINS`, `APP_ENV`, `METRICS_TOKEN`
- `INTERNAL_API_KEYS` (respaldo compatible `levels:`), `LEVEL_APPROVAL_ALLOWED_SERVICES`, `SYNC_RETRY_ALLOWED_SERVICES`, `QUESTION_REGEN_ALLOWED_SERVICES`
- `CURRICULUM_URL`, `EVALUATION_URL`, `ACTIVITIES_URL`, `GAMIFICATION_URL`, `CERTIFICATES_URL`
- `AUTHORING_ROLES`, `LEVEL_ATTEMPTS_PER_HOUR`, `CERTIFICATE_MIN_AVERAGE`, `POINTS_PER_LEVEL`, `POINTS_COURSE_BONUS`, `QUESTION_GENERATION_*`

La lista completa y su efecto están en `docs/TECHNICAL.md`.

## Pruebas

```bash
PYTHONPATH="backend/learning-paths;backend/shared;db" python -m pytest backend/learning-paths/tests -v
```
