# Quality Gates — `kronlearn-curriculum-service`

1. Los cursos generados pasan `validate_pedagogical_coherence` (módulos, mínimo `MIN_LESSONS_FOR_CERTIFICATE` = 10 niveles, actividades y pesos de rúbrica `~1.0`), con fallback determinista garantizado.
2. `recalibrate` ajusta ritmo, modalidad y objetivos según `EvaluationAndAdaptationSignal`, priorizando `remedial_content` frente a `accelerate`.
3. `PATCH /api/v1/curriculum/levels/{level_id}/approve` y CRUD de `QuickTraining` exigen RBAC (`admin`, `instructor`, `reviewer`) vía `user.has_any_role(...)`.
4. `QuickTraining` filtra siempre `active == True`, escapa comodines LIKE, soporta paginación (`limit`, `offset`) y nunca expone `correct_option` en lecturas.
5. Los endpoints internos DSAR (`/internal/privacy/*`) exigen `X-API-KEY` y están bloqueados externamente en `nginx.conf`.

```bash
PYTHONPATH="backend/kronlearn-curriculum-service;backend/kronlearn-shared;db" python -m pytest backend/kronlearn-curriculum-service/tests -v
```
