# `kronlearn-learning-paths-service`

Microservicio de **Rutas de Aprendizaje, Progresión por Curso y Evaluación de Niveles** de **KronLearn** (puerto `8003`).

## Instalación y Ejecución

```bash
pip install -r requirements.txt
pip install -e ../kronlearn-shared
uvicorn app.main:app --host 0.0.0.0 --port 8003
```

## Variables de Entorno (`.env.example`)
- `DATABASE_URL`, `JWT_PUBLIC_KEY_PATH`, `CORS_ALLOW_ORIGINS`, `INTERNAL_API_KEYS`
- `GAMIFICATION_URL`, `CERTIFICATES_URL`, `NOTIFICATIONS_URL`, `IA_LEVELS_TOKEN`
- `POINTS_PER_LEVEL` (`50`), `POINTS_COURSE_BONUS` (`200`)

## Pruebas

```bash
PYTHONPATH=backend/kronlearn-learning-paths-service python -m pytest backend/kronlearn-learning-paths-service/tests -v
```
