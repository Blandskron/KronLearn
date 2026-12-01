# KronLearn

**KronLearn** es una plataforma educativa modular, universal y adaptativa impulsada por inteligencia artificial. Analiza el perfil cognitivo y los objetivos de cada estudiante sobre cualquier temática, diseña rutas de aprendizaje con rúbricas dinámicas, evalúa competencias de forma continua, acompaña el bienestar del usuario y emite certificados digitales verificables.

---

## Estructura del Repositorio

```text
KronLearn/
├── backend/
│   ├── kronlearn-shared/                   # Contratos Pydantic v2, seguridad RS256/API-Key, observabilidad y orquestador
│   ├── kronlearn-auth-service/             # Identidad, JWT RS256 y RBAC (puerto 8000)
│   ├── kronlearn-learner-profile-service/  # Perfilamiento cognitivo y diagnóstico universal (puerto 8001)
│   ├── kronlearn-gamification-service/     # Puntos y ranking (puerto 8002)
│   ├── kronlearn-learning-paths-service/   # Progresión por curso y evaluación en servidor (puerto 8003)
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
├── ROADMAP.md
├── CONTRIBUTING.md
├── SECURITY.md
├── PRIVACY.md
├── GOVERNANCE.md
├── CODE_OF_CONDUCT.md
├── SUPPORT.md
├── CHANGELOG.md
├── LICENSE
└── NOTICE
```

## Inicio Rápido

```bash
# 1. Levantar todo el ecosistema con Docker Compose
docker compose -f deploy/docker-compose.yml up --build

# 2. Instalar paquete compartido en entorno local Python
pip install -e ./backend/kronlearn-shared --no-deps
```

## Documentación del Proyecto

- [Arquitectura del Sistema](ARCHITECTURE.md)
- [Guía para Agentes de IA](AGENTS.md)
- [Roadmap](ROADMAP.md)
- [Guía de Contribución](CONTRIBUTING.md)
- [Política de Seguridad](SECURITY.md)
- [Privacidad y Protección de Datos](PRIVACY.md)
- [Gobernanza](GOVERNANCE.md)
- [Código de Conducta](CODE_OF_CONDUCT.md)
- [Soporte](SUPPORT.md)
- [Registro de Cambios](CHANGELOG.md)
