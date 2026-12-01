---
name: rubric-evaluation-and-adaptation
description: Cómo extender criterios de evaluación por rúbrica, señales de adaptación y generación formativa en kronlearn-evaluation-service.
---

# Evaluación por Rúbricas en `kronlearn-evaluation-service`

## Procedimiento
1. Las evaluaciones deben calcular `overall_score` ponderado por `criterion.weight` de `RubricSpec`.
2. Emite acciones de adaptación (`remedial_content`, `accelerate`, `change_modality`, `suggest_break`, `adjust_pace`) usando los destinos `profiling_engine`, `curriculum_engine` o `both`.
3. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-evaluation-service python -m pytest backend/kronlearn-evaluation-service/tests -v
   ```
