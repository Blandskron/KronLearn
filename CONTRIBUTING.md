# Guía de Contribución (`CONTRIBUTING.md`)

¡Gracias por contribuir a **KronLearn**!

## Estándares de Desarrollo
1. **Estructura Agents-First**: Todo cambio en un servicio debe mantener actualizados su `README.md`, `AGENTS.md`, `docs/TECHNICAL.md`, `docs/QUALITY_GATES.md` y `.agents/skills/*/SKILL.md`.
2. **Calidad y Pruebas**:
   - Python: Cumplir tipado, Pydantic v2 y pasar `pytest` / `manage.py test` del módulo afectado.
   - Frontend: Pasar `npm run build` (`ng build`) sin errores de TypeScript o SSR.
   - Base de datos: Todo cambio de esquema se gestiona con migraciones reversibles en `backend/kronlearn-db/alembic/versions/`.
3. **Seguridad**: Nunca incluir credenciales, tokens, IPs privadas ni API keys en el código o en archivos de entorno de ejemplo.

## Flujo de Trabajo Local
1. Crea una rama descriptiva desde la rama principal.
2. Realiza tus cambios siguiendo las reglas del `AGENTS.md` del módulo correspondiente.
3. Ejecuta los Quality Gates del módulo antes de solicitar revisión.
