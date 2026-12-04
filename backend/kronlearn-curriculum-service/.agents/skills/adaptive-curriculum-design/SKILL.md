---
name: adaptive-curriculum-design
description: Cómo diseñar, recalibrar rutas curriculares y construir rúbricas dinámicas en kronlearn-curriculum-service.
---

# Diseño Curricular Adaptativo en `kronlearn-curriculum-service`

## Procedimiento
1. Todo curso generado debe retornar un `CourseBlueprint` válido (`kronlearn_shared.contracts`) y superar `validate_pedagogical_coherence` (`kronlearn_shared.orchestration`).
2. Usar `get_llm_gateway()` (`kronlearn_shared.ai`) configurado vía variables `LLM_*`. Si ningún proveedor remoto/local está disponible o la salida falla coherencia pedagógica, `_deterministic_blueprint` debe garantizar un curso completo de al menos 2 módulos y `MIN_LESSONS_FOR_CERTIFICATE` (10) niveles con rúbricas válidas.
3. Valida con:
   ```bash
   PYTHONPATH="backend/kronlearn-curriculum-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-curriculum-service/tests -v
   ```
