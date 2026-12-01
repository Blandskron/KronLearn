# AGENTS.md — KronLearn Ecosystem

## Visión y Estándar
**KronLearn** es un ecosistema modular **Agents-First & Human-Friendly**. Cada uno de los 14 módulos (`backend/kronlearn-*`, `frontend/` y `db/`) es autónomo y contiene exactamente:
- `README.md`: propósito, arquitectura, instalación, variables de entorno y ejecución.
- `AGENTS.md`: reglas, restricciones y protocolo de trabajo para agentes de IA.
- `docs/TECHNICAL.md`: endpoints, contratos, modelos de datos e integraciones.
- `docs/QUALITY_GATES.md`: criterios de aceptación y comandos de validación.
- `.agents/skills/<skill>/SKILL.md`: capacidades especializadas del módulo.

## Reglas Globales
1. Antes de editar un módulo, lee su `AGENTS.md`, `docs/TECHNICAL.md` y su `SKILL.md`.
2. Ejecuta siempre los Quality Gates del módulo (`docs/QUALITY_GATES.md`) antes de avanzar a otro.
3. Mantén la **transparencia de IA**: nunca expongas cantidad, identidad ni topología interna de agentes en el frontend o contratos públicos.
4. No almacenes secretos, credenciales ni claves API en el código fuente o bundles cliente.
5. No hagas `git push` sin confirmación explícita del usuario.
