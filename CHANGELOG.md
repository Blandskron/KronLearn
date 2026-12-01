# Registro de Cambios (`CHANGELOG.md`)

## [1.0.0] — Lanzamiento Inicial de KronLearn
### Características Principales
- **Ecosistema Modular**: 11 microservicios backend (`backend/`), paquete compartido (`backend/kronlearn-shared`), aplicación web Angular 20 (`frontend/kronlearn-app`), gobernanza de datos con Alembic (`db/`) y orquestación de despliegue (`deploy/docker-compose.yml`).
- **Aprendizaje Universal Adaptativo**: Perfilamiento cognitivo agnóstico a la temática, diseño curricular dinámico con rúbricas, evaluación continua por criterios, acompañamiento emocional con filtro ético y certificación digital PDF/HTML.
- **Seguridad y Observabilidad**: Autenticación JWT asimétrica RS256, validación `X-API-KEY` en tiempo constante (`hmac.compare_digest`), CORS estricto, endpoints `/health` y `/ready`, logging JSON y trazabilidad `X-Trace-ID`.
- **Estándar Agents-First & Human-Friendly**: Documentación autónoma (`README.md`, `AGENTS.md`, `docs/TECHNICAL.md`, `docs/QUALITY_GATES.md` y `.agents/skills/*/SKILL.md`) en los 14 módulos del repositorio.
