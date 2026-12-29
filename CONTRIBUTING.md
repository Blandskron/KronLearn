# Guía de Contribución

¡Gracias por contribuir a **KronLearn**! El proyecto es **Agents-First y Human-Friendly**: personas y agentes de IA siguen las mismas reglas, descritas en [`AGENTS.md`](AGENTS.md).

## Documentación por módulo
Cada módulo (`backend/*`, `frontend/`, `db/`) tiene exactamente tres archivos, y todo cambio los mantiene al día:
- `README.md`: propósito, instalación, variables de entorno y pruebas.
- `AGENTS.md`: reglas, protocolo de trabajo y **criterios de aceptación** con sus comandos.
- `docs/TECHNICAL.md`: endpoints, contratos, modelos de datos e integraciones.

Los cambios visibles van en [`CHANGELOG.md`](CHANGELOG.md); los de operación, en [`RUNBOOK.md`](RUNBOOK.md); los de esquema, en [`DATA_SCHEMA.md`](DATA_SCHEMA.md); la hoja de ruta, en [`ROADMAP.md`](ROADMAP.md); privacidad y cumplimiento, en [`PRIVACY.md`](PRIVACY.md).

## Estándares
1. **Pruebas:** pasa los criterios de aceptación del `AGENTS.md` del módulo (Python: `pytest`; frontend: typecheck, Vitest, Playwright y build).
2. **Base de datos:** todo cambio de esquema es una migración reversible en `db/alembic/versions/` reflejada en `db/models/unified_schema.py`. Las destructivas requieren aprobación humana.
3. **Contratos compartidos:** cambios en `backend/shared` (`LearnerProfile`, `CourseBlueprint`, `RubricSpec`, `EvaluationAndAdaptationSignal`, rutas `*_ENDPOINTS`) deben ser compatibles hacia atrás o traer plan de migración, y se validan en todos los servicios consumidores.
4. **Seguridad:** nunca incluyas credenciales, tokens, IPs privadas ni API keys en el código o en `.env.example`.

## Flujo de trabajo
- El repositorio mantiene dos ramas permanentes: **`develop`** (integración continua de etapas en curso) y **`main`** (línea estable / lanzamientos).
- Todo cambio pasa los criterios de aceptación del módulo y `npm run quality` antes de integrarse; las ramas temporales se eliminan al integrarse y toda acción sensible (`git push`, releases o migraciones destructivas) requiere aprobación humana explícita.

## Gobernanza
**KronLearn** es Open Source (MIT), liderado por **Bastián Landskron (`@Blandskron`)** con mantenedores por módulo, siguiendo el marco **KronForge**. Los mantenedores del ecosistema aprueban cambios en `backend/shared`, `db/`, `ARCHITECTURE.md` y políticas de seguridad; los de módulo, la calidad y los criterios de aceptación de su módulo.

## Código de Conducta
Nos comprometemos a mantener una comunidad abierta, respetuosa e inclusiva para todas las personas colaboradoras, estudiantes e investigadoras, sin distinción de edad, experiencia, género, identidad, origen o creencias:
- **Comportamiento esperado:** lenguaje respetuoso, constructivo y empático; retroalimentación técnica enfocada en el código y la arquitectura; aprendizaje continuo.
- **Comportamiento inaceptable:** acoso, insultos, ataques personales, discriminación, publicación de información privada de terceros o explotación deliberada de vulnerabilidades sin divulgación responsable.
- **Reporte confidencial:** `legal@blandskron.com`.

## Soporte y contacto
- Documentación técnica: el `README.md` y `docs/TECHNICAL.md` de cada módulo; despliegue local en `RUNBOOK.md`.
- Seguridad (sin issues públicos): `security@blandskron.com` — ver [`SECURITY.md`](SECURITY.md).
- Legal, conducta y licenciamiento: `legal@blandskron.com`.
