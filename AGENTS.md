# AGENTS.md — KronLearn Ecosystem (KronForge Standard)

## Visión y Estándar
**KronLearn** es un ecosistema Open Source (licencia **MIT**) y **Agents-First & Human-Friendly** gobernado bajo **KronForge v3.5.0**. Cada uno de los 14 módulos (`backend/kronlearn-*`, `frontend/` y `db/`) es autónomo y contiene:
- `README.md`: propósito, arquitectura, instalación, variables de entorno y ejecución.
- `AGENTS.md`: reglas, restricciones y protocolo de trabajo para agentes de IA.
- `docs/TECHNICAL.md`: endpoints, contratos, modelos de datos e integraciones.
- `docs/QUALITY_GATES.md`: criterios de aceptación y comandos de validación.
- `.agents/skills/<skill>/SKILL.md`: capacidades especializadas del módulo.

## Reglas Globales
1. Antes de editar un módulo, lee su `AGENTS.md`, `docs/TECHNICAL.md` y su `SKILL.md`.
2. Ejecuta siempre los Quality Gates del módulo (`docs/QUALITY_GATES.md`) y `npx --yes kronforge validate .` antes de avanzar a otro.
3. Mantén la **transparencia de IA**: nunca expongas cantidad, identidad ni topología interna de agentes en el frontend o contratos públicos.
4. No almacenes secretos, credenciales ni claves API en el código fuente, configuraciones o bundles cliente.
5. **Aprobación humana obligatoria**: solicita aprobación humana explícita antes de ejecutar acciones sensibles o irreversibles (`git push`, migraciones o rollbacks destructivos en producción, rotación de claves/secretos o publicación de releases).
6. Nunca inventes comandos, rutas ni resultados de pruebas; reporta únicamente evidencia observada.

## Comandos Canónicos del Repositorio
- **Validación KronForge**: `npm run quality` (`npx --yes kronforge validate . && npx --yes kronforge score .`)
- **Base de datos (`db/`)**: `PYTHONPATH=db python db/scripts/db_manager.py install` / `PYTHONPATH=db python -m pytest db/tests -v`
- **Paquete compartido**: `PYTHONPATH=backend/kronlearn-shared;db python -m pytest backend/kronlearn-shared/tests -v`
- **Frontend**: `npm --prefix frontend/kronlearn-app run build`
