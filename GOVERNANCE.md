# Gobernanza del Proyecto (`GOVERNANCE.md`)

## Estructura de Toma de Decisiones
**KronLearn** es un proyecto Open Source bajo licencia **MIT**, liderado por **Bastián Landskron (`@Blandskron`)** junto con sus mantenedores técnicos por módulo y colaboradores de la comunidad, siguiendo el marco **KronForge**.

- **Mantenedores de Ecosistema**: Aprueban cambios transversales en `backend/kronlearn-shared`, `db/`, `ARCHITECTURE.md` y políticas de seguridad.
- **Mantenedores de Módulo**: Responsables de la calidad, pruebas y cumplimiento de `docs/QUALITY_GATES.md` en cada microservicio o aplicación frontend.

## Cambios Arquitectónicos
Toda modificación que altere contratos compartidos (`LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal`) o el esquema unificado de base de datos requiere:
1. Compatibilidad hacia atrás o plan de migración documentado en `db/`.
2. Validación de pruebas en todos los servicios consumidores.
