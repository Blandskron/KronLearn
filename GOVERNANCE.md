# Gobernanza del Proyecto (`GOVERNANCE.md`)

## Estructura de Toma de Decisiones
**KronLearn** es mantenido por **Blandskron SpA** junto con sus mantenedores técnicos por módulo.

- **Mantenedores de Ecosistema**: Aprueban cambios transversales en `backend/kronlearn-shared`, `db/`, `ARCHITECTURE.md` y políticas de seguridad.
- **Mantenedores de Módulo**: Responsables de la calidad, pruebas y cumplimiento de `docs/QUALITY_GATES.md` en cada microservicio o aplicación frontend.

## Cambios Arquitectónicos
Toda modificación que altere contratos compartidos (`LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal`) o el esquema unificado de base de datos requiere:
1. Compatibilidad hacia atrás o plan de migración documentado en `db/`.
2. Validación de pruebas en todos los servicios consumidores.
