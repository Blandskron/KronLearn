# Quality Gates — `kronlearn-learning-paths-service`

1. Completar el Curso 1 no bloquea el Nivel 1 del Curso 2.
2. `GET /levels/{id}/questions` nunca incluye `correct_option`.
3. `POST /levels/{user_ref}/generate-next` rechaza peticiones sin `X-API-KEY` válida (`401`/`403`).

```bash
PYTHONPATH=backend/kronlearn-learning-paths-service python -m pytest backend/kronlearn-learning-paths-service/tests -v
```
