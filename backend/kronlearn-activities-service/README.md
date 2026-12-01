# `kronlearn-activities-service`

Microservicio de **Actividades, Progreso Granular, Logros y Glosario Contextual** de **KronLearn** (puerto `8004`).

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
- `PROFILE_URL`, `GAMIFICATION_URL`, `LEVELS_URL`, `CERTIFICATES_URL`: URLs de servicios vecinos.
- `POINTS_PER_TIER`: Puntos por nivel de logro (por defecto `5000`).

## Ejemplo de Uso

```bash
curl -H "Authorization: Bearer <JWT>" http://localhost:8004/api/v1/activities/progress-summary
```

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-activities-service python -m pytest backend/kronlearn-activities-service/tests -v
```
