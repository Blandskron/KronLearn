---
name: rubric-evaluation-and-adaptation
description: Cómo extender criterios de evaluación por rúbrica, señales de adaptación, apelaciones humanas y generación formativa en kronlearn-evaluation-service.
---

# Evaluación por Rúbricas en `kronlearn-evaluation-service`

## Procedimiento
1. Las evaluaciones deben calcular `overall_score` ponderado por `criterion.weight` de la rúbrica controlada por servidor y sincronizar `EvaluationRecord.id = signal.evaluation_id`.
2. Emite acciones de adaptación (`remedial_content`, `accelerate`, `change_modality`, `suggest_break`, `adjust_pace`) usando los destinos `profiling_engine`, `curriculum_engine` o `both` (excluyendo `target_agent` en respuestas públicas).
3. Usar `get_llm_gateway()` (`kronlearn_shared.ai`) configurado con variables `LLM_*` y mantener respaldo determinista completo.
4. Valida con:
   ```bash
   PYTHONPATH="backend/kronlearn-evaluation-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-evaluation-service/tests -v
   ```
