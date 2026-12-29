# KronLearn

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Standard: KronForge](https://img.shields.io/badge/Standard-KronForge%20v3.5-blue.svg)](https://github.com/Blandskron/KronForge)
[![Open Source](https://img.shields.io/badge/Open%20Source-Agents--First-brightgreen.svg)](AGENTS.md)

**KronLearn** es una plataforma educativa **Open Source y de uso libre (Licencia MIT)**, modular, universal y adaptativa impulsada por inteligencia artificial. Analiza el perfil cognitivo y los objetivos de cada estudiante sobre **cualquier temática** (IA, programación, matemáticas, ciencias, idiomas, liderazgo, etc.), diseña rutas de aprendizaje con rúbricas dinámicas, evalúa competencias de forma continua, acompaña el bienestar del usuario y emite certificados digitales verificables.

Autoría y mantenimiento inicial: **Bastián Landskron (`@Blandskron`)**. Software libre bajo [MIT License](LICENSE).

**Presentación visual:** [`index.html`](index.html) explica la aplicación con todas las capturas y se publica con GitHub Pages en https://blandskron.github.io/KronLearn/ (Settings → Pages → *Deploy from a branch* → `main` / `/ (root)`).

![Dashboard de KronLearn](docs/screenshots/20-dashboard.png)

---

## Recorrido por la Aplicación

Capturas reales de la aplicación levantada con `npm run up` (escritorio 1440×900 y móvil 390×844), tomadas con una cuenta de estudiante de prueba y con el superusuario local. Están en [`docs/screenshots/`](docs/screenshots/).

### 1. Acceso público

| Landing | Inicio de sesión |
|---|---|
| ![Landing](docs/screenshots/00-landing.png) | ![Login](docs/screenshots/02-login.png) |
| **Registro directo** de cuenta (con verificación por correo) | **Recuperar contraseña** |
| ![Registro](docs/screenshots/03-registro.png) | ![Recuperar contraseña](docs/screenshots/04-recuperar-contrasena.png) |
| **Verificación pública** de certificados (SHA-256, PDF y W3C VC) | **Página 404** |
| ![Verificación pública](docs/screenshots/05-verificacion-publica.png) | ![404](docs/screenshots/06-pagina-404.png) |

<details><summary>Landing completa</summary>

![Landing completa](docs/screenshots/01-landing-completa.png)

</details>

### 2. Onboarding y diagnóstico (3 pasos)

| Paso 1: qué y para qué aprender | Paso 1: consentimientos por finalidad |
|---|---|
| ![Perfil](docs/screenshots/10-onboarding-perfil.png) | ![Consentimientos](docs/screenshots/10b-onboarding-consentimientos.png) |
| **Paso 2:** diagnóstico de estilo de aprendizaje | **Paso 3:** perfil y ruta preparados |
| ![Diagnóstico](docs/screenshots/11-onboarding-diagnostico.png) | ![Resultado](docs/screenshots/12-onboarding-resultado.png) |

### 3. Aprender: dashboard, cursos y lecciones

| Dashboard | Generador universal de cursos con IA |
|---|---|
| ![Dashboard](docs/screenshots/20-dashboard.png) | ![Generador](docs/screenshots/21-generador-cursos-ia.png) |
| **Mis cursos** (curso generado de 10 lecciones) | **Workspace del curso** con ruta desbloqueable |
| ![Mis cursos](docs/screenshots/23-mis-cursos.png) | ![Workspace](docs/screenshots/24-curso-workspace.png) |
| **Evaluación de la lección** (10 preguntas) | **Respondiendo** |
| ![Preguntas](docs/screenshots/25-leccion-preguntas.png) | ![Respondiendo](docs/screenshots/25b-leccion-respondiendo.png) |
| **Resultado** con preguntas para repasar | |
| ![Resultado](docs/screenshots/26-leccion-resultado.png) | |

### 4. Práctica y evaluación formativa

| Glosario de competencias | Flashcards con repaso espaciado (SM-2) |
|---|---|
| ![Glosario](docs/screenshots/30-glosario-competencias.png) | ![Flashcards](docs/screenshots/31-flashcards-repaso-espaciado.png) |
| **Entrenamiento rápido** | **Reto interactivo** validado en servidor |
| ![Entrenamiento](docs/screenshots/32-entrenamiento-rapido.png) | ![Reto](docs/screenshots/33-reto-interactivo.png) |
| **Evaluación por rúbrica** con revisión humana | |
| ![Rúbrica](docs/screenshots/34-evaluacion-rubrica.png) | |

### 5. Progreso, gamificación y comunidad

| Mi progreso: XP, rango, racha e insignias | Leaderboard con alias anónimos |
|---|---|
| ![Progreso](docs/screenshots/40-progreso-xp.png) | ![Leaderboard](docs/screenshots/41-leaderboard.png) |
| **Notificaciones** | **Desafíos 1v1** entre pares |
| ![Notificaciones](docs/screenshots/42-notificaciones.png) | ![Desafíos](docs/screenshots/43-desafios.png) |
| **Enviar desafío** | **Foro de discusión** |
| ![Enviar desafío](docs/screenshots/44-enviar-desafio.png) | ![Foro](docs/screenshots/51-foro-discusion.png) |
| **Tutor IA** (acompañamiento conversacional) | |
| ![Tutor IA](docs/screenshots/50-tutor-ia.png) | |

### 6. Certificados, privacidad y temas

| Mis certificaciones | Verificar certificado |
|---|---|
| ![Mis certificaciones](docs/screenshots/60-mis-certificaciones.png) | ![Verificar](docs/screenshots/61-verificar-certificado.png) |
| **Privacidad y preferencias** (consentimientos, ARCO) | **Tema oscuro** |
| ![Privacidad](docs/screenshots/70-privacidad-preferencias.png) | ![Tema oscuro](docs/screenshots/71-tema-oscuro.png) |

### 7. Administración y autoría

| Consola de administración | Salud de microservicios en vivo |
|---|---|
| ![Consola admin](docs/screenshots/80-admin-consola.png) | ![Salud servicios](docs/screenshots/81-admin-salud-servicios.png) |
| **Diseñador de rutas** | **Aprobación de niveles** |
| ![Diseñador de rutas](docs/screenshots/82-disenador-rutas.png) | ![Aprobación](docs/screenshots/83-aprobacion-niveles.png) |
| **Autoría de cursos** | **Editor de curso** con checklist de publicación |
| ![Autoría](docs/screenshots/84-autoria-cursos.png) | ![Editor](docs/screenshots/85-editor-curso.png) |
| **Revisiones de certificados** | **Emitir certificado** |
| ![Revisiones](docs/screenshots/86-revisiones-certificados.png) | ![Emitir certificado](docs/screenshots/87-emitir-certificado.png) |

### 8. Móvil

| Landing | Dashboard | Mis cursos |
|---|---|---|
| ![Móvil landing](docs/screenshots/90-movil-landing.png) | ![Móvil dashboard](docs/screenshots/91-movil-dashboard.png) | ![Móvil cursos](docs/screenshots/92-movil-cursos.png) |

---

## Estructura del Repositorio

```text
KronLearn/
├── kroniam/                   # Manifiesto app.toml, compose y scripts locales de KronIAM (blandskron/kroniam:1.1.0)
├── backend/
│   ├── shared/                # Paquete kronlearn_shared: contratos Pydantic v2, KronIAM RFC 7662 / client_credentials, API-Key y orquestador
│   ├── learner-profile/       # Perfilamiento cognitivo y diagnóstico universal (puerto 8001)
│   ├── gamification/          # Puntos, ledger, ranking, rangos, insignias y rachas (puerto 8002)
│   ├── learning-paths/        # Cursos, evaluación en servidor, catálogo de instructores y certificación (puerto 8003)
│   ├── activities/            # Actividades, progreso granular, logros y glosario (puerto 8004)
│   ├── notifications/         # Notificaciones in-app (puerto 8005)
│   ├── evaluation/            # Evaluación por rúbricas y debates comunitarios (puerto 8006)
│   ├── curriculum/            # Diseño y recalibración curricular y práctica rápida (puerto 8007)
│   ├── certificates/          # Emisión, verificación y PDF WeasyPrint (puerto 8008)
│   ├── coaching/              # Acompañamiento conversacional, filtro ético y fatiga (puerto 8020)
│   └── challenges/            # Retos colaborativos entre pares (puerto 8030)
├── frontend/
│   └── kronlearn-app/         # Aplicación Angular 20 (SPA/SSR) y Proxy Nginx (puerto 4200 / 80)
├── deploy/
│   └── docker-compose.yml     # Orquestación de contenedores del ecosistema
├── db/
│   ├── alembic/               # Migraciones reversibles Alembic
│   └── models/unified_schema.py
├── ARCHITECTURE.md            # Arquitectura global del ecosistema
├── AGENTS.md                  # Reglas y contratos para agentes de IA
├── DATA_SCHEMA.md             # Inventario único de tablas (kronlearn_db)
├── RUNBOOK.md                 # Operación, despliegue, migraciones e incidentes
├── PRIVACY.md                 # Privacidad, inventario de datos, cumplimiento y ADRs
├── SECURITY.md                # Controles de seguridad y reporte de vulnerabilidades
├── ROADMAP.md                 # Hoja de ruta única del proyecto
├── CHANGELOG.md               # Historial de cambios
├── CONTRIBUTING.md            # Contribución, código de conducta, gobernanza y soporte
├── docs/screenshots/          # Capturas de la aplicación (README e index.html)
├── index.html                 # Presentación para GitHub Pages
├── LICENSE
└── NOTICE
```

## Inicio Rápido (1 Comando Docker)

Requisitos: Docker Desktop abierto y Node.js (solo para `npm`). En Windows:

```powershell
npm run up
```

El comando:
- crea `.env` desde `.env.example` si no existe y genera los secretos locales (claves inter-servicio, cifrado y firma de certificados). Un `.env` existente no se sobrescribe;
- arranca **Mailpit** (`http://localhost:8025`) y **KronIAM** (`blandskron/kroniam:1.1.0`), registra `kroniam/app.toml` (`first_party = true`, clientes `frontend`, `api` y las 11 cuentas de servicio `svc-*`) junto con `kroniam/capabilities.toml` (`email`, `signup`, `recovery`), y sincroniza los identificadores y secretos en `.env` y `kroniam/app.env`;
- construye las imágenes, aplica las migraciones y arranca los 10 microservicios FastAPI, PostgreSQL, Mailpit, KronIAM y el frontend;
- espera a que todo esté sano y comprueba el frontend y KronIAM. Si algo falla, termina con error y dice qué servicio revisar.

Aplicación: http://localhost:4200 · Bandeja de correo local (Mailpit): http://localhost:8025 · Consola KronIAM: http://localhost:8080 (en el primer arranque se muestra el enlace de un solo uso para elegir la contraseña del propietario). `npm run logs` muestra los logs y `npm run down` detiene todo (los datos se conservan; `docker compose -f deploy/docker-compose.yml down -v` los borra).

También puedes gestionar KronIAM de forma independiente desde `kroniam/`:

```bash
sh kroniam/kroniam.sh tu@correo.org          # primer arranque (Linux/macOS/Git Bash)
# o en PowerShell:
powershell -ExecutionPolicy Bypass -File kroniam/kroniam.ps1 tu@correo.org
docker compose -f kroniam/compose.yaml stop  # parar sin perder datos
```

Para despliegues reales con HTTPS/TLS, sigue la guía oficial de producción de KronIAM: https://github.com/Blandskron/KronIAM/blob/main/docs/guias/produccion.md.

En macOS o Linux, con un `.env` completo (ver `.env.example`):

```bash
docker compose --env-file .env -f deploy/docker-compose.yml up --build -d
```

### Desarrollo Local (Opcional)

```bash
PYTHONPATH=db python db/scripts/db_manager.py install
pip install -e ./backend/shared --no-deps
npm run quality
```

## Documentación del Proyecto

- [Arquitectura del Sistema](ARCHITECTURE.md)
- [Esquema de Datos (`kronlearn_db`)](DATA_SCHEMA.md)
- [Runbook Operativo](RUNBOOK.md)
- [Guía para Agentes de IA](AGENTS.md)
- [Privacidad, Cumplimiento e Inventario de Datos](PRIVACY.md)
- [Hoja de Ruta (`ROADMAP.md`)](ROADMAP.md)
- [Política de Seguridad](SECURITY.md)
- [Contribución, Código de Conducta, Gobernanza y Soporte](CONTRIBUTING.md)
- [Registro de Cambios](CHANGELOG.md)

Cada módulo documenta lo suyo en `README.md` (personas), `AGENTS.md` (reglas y criterios de aceptación) y `docs/TECHNICAL.md` (endpoints y contratos).
