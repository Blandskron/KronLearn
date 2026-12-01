---
name: adaptive-curriculum-design
description: Cómo diseñar, recalibrar rutas curriculares y construir rúbricas dinámicas en kronlearn-curriculum-service.
---

# Diseño Curricular Adaptativo en `kronlearn-curriculum-service`

## Procedimiento
1. Todo curso generado debe retornar un `CourseBlueprint` válido (`kronlearn_shared.contracts`).
2. Si `OPENAI_API_KEY` no está disponible o falla, `_deterministic_blueprint` debe garantizar un curso completo de al menos 2 módulos con rúbricas válidas.
3. Valida con:
   ```bash
   PYTHONPATH=backend/kronlearn-curriculum-service python -m pytest backend/kronlearn-curriculum-service/tests -v
   ```
