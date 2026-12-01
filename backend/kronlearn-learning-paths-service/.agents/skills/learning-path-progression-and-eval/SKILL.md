---
name: learning-path-progression-and-eval
description: Cómo gestionar progresión por curso, materialización de CourseBlueprint y evaluación en servidor en kronlearn-learning-paths-service.
---

# Progresión y Evaluación en `kronlearn-learning-paths-service`

## Procedimiento
1. Todo cálculo de bloqueo (`locked`) debe reiniciarse (`previous_passed = True`) al iterar cada `Course`.
2. Las respuestas enviadas en `/levels/evaluate` se comparan exclusivamente contra `LevelQuestion.correct_option` en BD.
3. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-learning-paths-service python -m pytest backend/kronlearn-learning-paths-service/tests -v
   ```
