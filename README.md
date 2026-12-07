# KronLearn

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Standard: KronForge](https://img.shields.io/badge/Standard-KronForge%20v3.5-blue.svg)](https://github.com/Blandskron/KronForge)
[![Open Source](https://img.shields.io/badge/Open%20Source-Agents--First-brightgreen.svg)](AGENTS.md)

**KronLearn** es una plataforma educativa **Open Source y de uso libre (Licencia MIT)**, modular, universal y adaptativa impulsada por inteligencia artificial. Analiza el perfil cognitivo y los objetivos de cada estudiante sobre **cualquier temática** (IA, programación, matemáticas, ciencias, idiomas, liderazgo, etc.), diseña rutas de aprendizaje con rúbricas dinámicas, evalúa competencias de forma continua, acompaña el bienestar del usuario y emite certificados digitales verificables.

Autoría y mantenimiento inicial: **Bastián Landskron (`@Blandskron`)**. Software libre bajo [MIT License](LICENSE).

---

## Estructura del Repositorio

```text
KronLearn/
├── backend/
│   ├── kronlearn-shared/                   # Contratos Pydantic v2, seguridad RS256/API-Key, observabilidad y orquestador
│   ├── kronlearn-auth-service/             # Identidad, JWT RS256 y RBAC (puerto 8000)
│   ├── kronlearn-learner-profile-service/  # Perfilamiento cognitivo y diagnóstico universal (puerto 8001)
│   ├── kronlearn-gamification-service/     # Puntos, ledger, ranking, rangos, insignias y rachas (puerto 8002)
│   ├── kronlearn-learning-paths-service/   # Cursos, evaluación en servidor, catálogo de instructores y certificación (puerto 8003)
│   ├── kronlearn-activities-service/       # Actividades, progreso granular, logros y glosario (puerto 8004)
│   ├── kronlearn-notifications-service/    # Notificaciones in-app (puerto 8005)
│   ├── kronlearn-evaluation-service/       # Evaluación por rúbricas y debates comunitarios (puerto 8006)
│   ├── kronlearn-curriculum-service/       # Diseño y recalibración curricular y práctica rápida (puerto 8007)
│   ├── kronlearn-certificates-service/     # Emisión, verificación y PDF WeasyPrint (puerto 8008)
│   ├── kronlearn-coaching-service/         # Acompañamiento conversacional, filtro ético y fatiga (puerto 8020)
│   └── kronlearn-challenges-service/       # Retos colaborativos entre pares (puerto 8030)
├── frontend/
│   └── kronlearn-app/                      # Aplicación Angular 20 (SPA/SSR) y Proxy Nginx (puerto 4200 / 80)
├── deploy/
│   └── docker-compose.yml                  # Orquestación de contenedores del ecosistema
├── db/
│   ├── alembic/                            # Migraciones reversibles Alembic
│   └── models/unified_schema.py            # Esquema unificado multi-temática
├── ARCHITECTURE.md
├── AGENTS.md
├── DATA_SCHEMA.md
├── RUNBOOK.md
├── CLAUDE.md                               # Adaptador para Claude Code (remite a AGENTS.md)
├── CONTRIBUTING.md                         # Contribución, gobernanza y soporte
├── SECURITY.md
├── PRIVACY.md
├── CODE_OF_CONDUCT.md
├── CHANGELOG.md
├── docs/compliance/                        # Privacidad y cumplimiento normativo
├── LICENSE
└── NOTICE
```

## Inicio Rápido (1 Comando Docker)

Requisitos: Docker Desktop abierto y Node.js (solo para `npm`). En Windows:

```powershell
npm run up
```

El comando:
- crea `.env` desde `.env.example` si no existe y genera los secretos locales (claves inter-servicio, cifrado y superusuario `admin_kron`). Un `.env` existente no se sobrescribe;
- construye las imágenes, aplica las migraciones y arranca los 11 servicios, PostgreSQL y el frontend;
- espera a que todo esté sano y comprueba el frontend y el proxy de APIs. Si algo falla, termina con error y dice qué servicio revisar.

Aplicación: http://localhost:4200. La contraseña del administrador queda en `.env` (`KRONLEARN_ADMIN_PASSWORD`). `npm run logs` muestra los logs y `npm run down` detiene todo (los datos se conservan; `docker compose -f deploy/docker-compose.yml down -v` los borra).

En macOS o Linux, con un `.env` completo (ver `.env.example`):

```bash
docker compose --env-file .env -f deploy/docker-compose.yml up --build -d
```

### Desarrollo Local (Opcional)

```bash
PYTHONPATH=db python db/scripts/db_manager.py install
pip install -e ./backend/kronlearn-shared --no-deps
npm run quality
```

## Documentación del Proyecto

- [Arquitectura del Sistema](ARCHITECTURE.md)
- [Esquema de Datos (`kronlearn_db`)](DATA_SCHEMA.md)
- [Runbook Operativo](RUNBOOK.md)
- [Guía para Agentes de IA](AGENTS.md)
- [Auditoría de Privacidad y Cumplimiento](docs/compliance/README.md)
- [Contribución, gobernanza y soporte](CONTRIBUTING.md)
- [Política de Seguridad](SECURITY.md)
- [Privacidad y Protección de Datos](PRIVACY.md)
- [Código de Conducta](CODE_OF_CONDUCT.md)
- [Registro de Cambios](CHANGELOG.md)

Cada módulo documenta lo suyo en `README.md` (personas), `AGENTS.md` (reglas y criterios de aceptación) y `docs/TECHNICAL.md` (endpoints y contratos).
