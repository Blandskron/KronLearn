---
name: contract-and-orchestration-evolution
description: Cómo evolucionar contratos Pydantic v2 compartidos, seguridad RS256/API-Key y capacidades de orquestación en kronlearn-shared sin romper los microservicios consumidores.
---

# Evolución de Contratos y Orquestación en `kronlearn-shared`

## Cuándo Usar Esta Skill
Cuando necesites añadir campos o capacidades a `LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal` o `AgentOrchestrator`.

## Procedimiento
1. **Añadir cambios compatibles**: Todo campo nuevo en `kronlearn_shared/contracts/agents.py` debe tener valor por defecto (`default=...` o `default_factory=...`) para no romper deserialización en servicios existentes.
2. **Mantener transparencia de IA**: Usa identificadores funcionales (`profiling_engine`, `curriculum_engine`, `evaluation_engine`) en `RecommendedAdaptation.target_agent` o metadatos de traza.
3. **Actualizar validadores**: Si la regla pedagógica cambia, actualiza `kronlearn_shared/orchestration/quality.py`.
4. **Verificar**:
   ```bash
   python -m pytest backend/kronlearn-shared/tests -v
   ```
