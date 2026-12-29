# AGENTS.md — KronLearn Ecosystem (KronForge Standard)

## Visión y Estándar
**KronLearn** es un ecosistema Open Source (licencia **MIT**) y **Agents-First & Human-Friendly** gobernado bajo **KronForge v3.5.0**. Cada uno de los 13 módulos (`backend/*`, `frontend/` y `db/`) es autónomo y contiene exactamente tres documentos:
- `README.md`: propósito, instalación, variables de entorno y pruebas (para personas).
- `AGENTS.md`: reglas, protocolo de trabajo, procedimientos al modificar el módulo y **criterios de aceptación** con sus comandos.
- `docs/TECHNICAL.md`: endpoints, contratos, modelos de datos e integraciones.

Documentos transversales únicos en la raíz (1 archivo por tema): [`README.md`](README.md), [`ARCHITECTURE.md`](ARCHITECTURE.md), [`DATA_SCHEMA.md`](DATA_SCHEMA.md) (inventario de las 46 tablas), [`RUNBOOK.md`](RUNBOOK.md) (operación y migraciones), [`PRIVACY.md`](PRIVACY.md) (privacidad y cumplimiento), [`SECURITY.md`](SECURITY.md), [`CONTRIBUTING.md`](CONTRIBUTING.md) (contribución, código de conducta y gobernanza), [`ROADMAP.md`](ROADMAP.md) y [`CHANGELOG.md`](CHANGELOG.md).

## Reglas Globales
1. Antes de editar un módulo, lee su `AGENTS.md` y su `docs/TECHNICAL.md`.
2. Cumple los criterios de aceptación del `AGENTS.md` del módulo y `npx --yes kronforge validate .` antes de avanzar a otro.
3. Mantén la **transparencia de IA**: nunca expongas cantidad, identidad ni topología interna de agentes en el frontend o contratos públicos.
4. No almacenes secretos, credenciales ni claves API en el código fuente, configuraciones o bundles cliente.
5. **Aprobación humana obligatoria**: solicita aprobación humana explícita antes de ejecutar acciones sensibles o irreversibles (`git push`, migraciones o rollbacks destructivos en producción, rotación de claves/secretos o publicación de releases).
6. Nunca inventes comandos, rutas ni resultados de pruebas; reporta únicamente evidencia observada.
7. Mantén la documentación mínima y única (un solo archivo por tema): actualiza el archivo existente que corresponda antes de crear uno nuevo.

## Comandos Canónicos del Repositorio
- **Validación KronForge**: `npm run quality` (`npx --yes kronforge validate . && npx --yes kronforge score .`)
- **Base de datos (`db/`)**: `PYTHONPATH=db python db/scripts/db_manager.py install` / `PYTHONPATH=db python -m pytest db/tests -v`
- **Paquete compartido (`backend/shared`)**: `PYTHONPATH=backend/shared;db python -m pytest backend/shared/tests -v`
- **Frontend**: `npm --prefix frontend/kronlearn-app run build`
