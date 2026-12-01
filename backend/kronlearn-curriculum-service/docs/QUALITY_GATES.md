# Quality Gates — `kronlearn-curriculum-service`

1. Los cursos generados pasan `validate_pedagogical_coherence` (módulos, niveles, actividades y pesos de rúbrica `~1.0`).
2. `recalibrate` ajusta ritmo y objetivos según `EvaluationAndAdaptationSignal`.
3. `QuickTraining` filtra siempre `active == True` y soporta paginación (`limit`, `offset`).

```bash
PYTHONPATH=backend/kronlearn-curriculum-service python -m pytest backend/kronlearn-curriculum-service/tests -v
```
