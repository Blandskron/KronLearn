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
- `JWT_PUBLIC_KEY_PATH`: Ruta a la clave pública RS256.
- `CORS_ALLOW_ORIGINS`: Orígenes permitidos separados por coma.
- `INTERNAL_API_KEYS` / `IA_ACTIVITIES_TOKEN`: Claves para autenticación inter-servicio (`X-API-KEY`) en endpoints administrativos y de sincronización en lote (`/batch`).
- `PROFILE_URL`, `GAMIFICATION_URL`, `LEVELS_URL`, `CERTIFICATES_URL`: URLs de servicios vecinos.
- `POINTS_PER_TIER`: Puntos por nivel de insignia (por defecto `5000`).

## Ejemplo de Uso

```bash
curl -H "Authorization: Bearer <JWT>" http://localhost:8004/api/v1/activities/progress-summary
curl -H "Authorization: Bearer <JWT>" http://localhost:8004/api/v1/glossary/flashcards/due
```

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-activities-service;backend/kronlearn-shared;db python -m pytest backend/kronlearn-activities-service/tests -v
```
