# Registro de Cambios (`CHANGELOG.md`)

## [Sin publicar] — Cuentas de servicio/agente en KronIAM `1.1.0` (`client_credentials` + `subject_type`) y consolidación final de documentación `.md`
> Verificado: registro en vivo de las 11 cuentas de servicio `svc-*` contra `blandskron/kroniam:1.1.0` (`kroniam register-application /kit/app.toml`), Ruff (`backend db tests`), Bandit (`-c pyproject.toml`), `db/tests` (`14/14`), `backend/shared/tests` (`106/106`), `tests/e2e_http/test_kroniam_stub.py` (`2/2`), las suites pytest de los 10 microservicios FastAPI en verde, 50 archivos `.md` canónicos (1 por tema en la raíz + 3 por módulo) e higiene de ramas (`main` / `develop`) con `npm run quality` (`kronforge validate` en `PASS` `0/0` + `kronforge score`).

### Cuentas de Servicio y Agente en KronIAM `1.1.0` (`backend/shared` `0.16.0` + 10 servicios + `kroniam/`)
- **`kronlearn-shared` `0.16.0`**:
  - `ServiceTokenProvider` obtiene y cachea en memoria tokens opacos OAuth 2.0 `client_credentials` (`resource=<KRONIAM_RESOURCE>`, margen de seguridad de 30 s sobre `expires_in`) contra `/oauth/token` de KronIAM; `AuthUser.is_machine_subject` y `extract_service_identity()` validan `subject_type in {"service", "agent"}` y exigen exactamente un rol `service.<nombre>`.
  - `verify_internal_caller`, `create_internal_service_dependency`, `resolve_internal_auth` / `aresolve_internal_auth` y `create_internal_or_admin_dependency` unifican la autenticación inter-servicio: priorizan `Authorization: Bearer` de cuenta de servicio KronIAM con exclusión mutua estricta respecto de tokens humanos (`401` si un token humano intenta usar rutas internas o si un token de servicio intenta usar rutas humanas) y mantienen respaldo compatible a `X-API-KEY` (`INTERNAL_API_KEYS`).
  - `create_internal_privacy_router`, `ConsentChecker` y `send_notification` adoptan automáticamente tokens de cuenta de servicio KronIAM con respaldo a `X-API-KEY`; `KronIAMMock` y `tests/e2e_http/kroniam_stub.py` incorporan `POST /oauth/token` (`grant_type=client_credentials`), `register_service_client()` e `issue_service_token()`.
- **10 microservicios FastAPI y despliegue (`kroniam/app.toml`, `deploy/docker-compose.yml`, `scripts/up.ps1`)**:
  - `kroniam/app.toml` declara los 11 roles `service.{profile,gamification,levels,activities,notifications,evaluation,curriculum,certificates,coaching,challenges,ops}` y los 11 clientes `svc-*` (`kind = "service"`).
  - `deploy/docker-compose.yml` inyecta a cada contenedor únicamente su propio par `KRONIAM_SERVICE_CLIENT_ID`/`SECRET` (principio de mínimo privilegio), `scripts/up.ps1` sincroniza `KRONIAM_SVC_*` en `.env` y los validadores de `APP_ENV=prod` en `gamification`, `notifications` y `learner-profile` permiten operar exclusivamente con credenciales de servicio KronIAM sin `INTERNAL_API_KEYS`.

### Depuración, Fusión y Actualización Integral de Archivos `.md` (50 archivos canónicos)
- **Eliminación y fusión en la raíz (10 documentos únicos, 1 por tema)**: fusionado `CODE_OF_CONDUCT.md` dentro de [`CONTRIBUTING.md`](CONTRIBUTING.md) y eliminados `CODE_OF_CONDUCT.md`, `CLAUDE.md` y `GEMINI.md` (conservando [`AGENTS.md`](AGENTS.md) como fuente única en la raíz y `.github/copilot-instructions.md` en `.github/`).
- **Sincronización de [`DATA_SCHEMA.md`](DATA_SCHEMA.md), [`ARCHITECTURE.md`](ARCHITECTURE.md), [`SECURITY.md`](SECURITY.md), [`PRIVACY.md`](PRIVACY.md), [`RUNBOOK.md`](RUNBOOK.md), [`ROADMAP.md`](ROADMAP.md) y los 13 módulos (`39` archivos)**: completado el inventario exacto de las 46 tablas en `DATA_SCHEMA.md` (`user_flashcard_progress`, `certificate_credentials`, `certificate_audit_events`), documentado el flujo `first_party` y las cuentas `svc-*` en los 13 módulos, y depurada la tarea completada en `ROADMAP.md` (restan 6 tareas hacia `v1.0.0`).

## [Sin publicar] — Validación operativa local en vivo contra KronIAM `1.1.0`, marca propia (`first_party`) y registro abierto
> Verificado en vivo sobre el stack Docker local completo levantado con `npm run up` (`postgres`, `db-migrate` en `0`, `mailpit`, `blandskron/kroniam:1.1.0`, 10 microservicios FastAPI y `frontend` sanos), navegador real sobre `http://localhost:4200`, `http://localhost:8080` y `http://localhost:8025`, logs de contenedores (0 errores `5xx` / `Traceback`), `typecheck`, `eslint --max-warnings=0`, Vitest, `ng build` (Browser + SSR), Playwright `e2e/smoke.spec.ts` (`3/3` sobre el stack Docker) y `npm run quality` (`kronforge validate` + `score`).

### Marca propia (`first_party = true`) y registro abierto (`signup` / `recovery`)
- **`kroniam/app.toml` + `kroniam/capabilities.toml` + `kroniam/preparar.sh`**: activado `first_party = true` (ADR-25 de KronIAM: oculta marca/pie de KronIAM y omite la pantalla de permiso OAuth `"Permitir"` y el paso intermedio al cerrar sesión) y habilitadas de forma declarativa las capacidades `email`, `signup` (expone `prompt=create`) y `recovery`.
- **`deploy/docker-compose.yml`, `scripts/up.ps1`, `.env.example` y [`RUNBOOK.md`](RUNBOOK.md)**: añadido `mailpit` (`ghcr.io/axllent/mailpit:latest`, bandeja web local en `http://localhost:8025`, remitente `KronLearn <hola@kronlearn.local>`) para probar registro abierto y recuperación por correo en local sin servidor SMTP externo.
- **Frontend (`frontend/kronlearn-app`)**: eliminadas todas las menciones visibles a KronIAM, OpenID Connect y PKCE en `/login`, `/register`, `/forgot-password`, `/reset-password`, `/auth/callback` y `/settings/privacy`; `/login` y `/register` inician el acceso/registro automáticamente en 1 clic desde la landing (sin pantalla intermedia ni bucles gracias a `?reason=expired` / `?manual=1`), el cierre de sesión retorna a la landing (`/`) y se añaden `login.page.spec.ts`, `register.page.spec.ts` y `e2e/smoke.spec.ts` actualizado.
- **Prueba en vivo de registro abierto**: verificado de extremo a extremo desde `Crear cuenta gratis` (`prompt=create`) → `Crear una cuenta · KronLearn` → correo desde `KronLearn <hola@kronlearn.local>` en Mailpit → activación de cuenta y acceso a KronLearn con APIs en `200 OK` y sin marca KronIAM visible.

### Validación End-to-End de Identidad y Seguridad (KronIAM `1.1.0`)
- **Arranque local y propietario**: levantado el stack con `npm run up`, completada la contraseña del propietario (`admin@kronlearn.local`) mediante enlace de un solo uso (`kroniam recover owner`) y verificado el registro de la aplicación `kronlearn` (clientes `frontend` PKCE y `api` de introspección RFC 7662) en `Organización principal`.
- **Login OIDC + PKCE `S256` y `/auth/callback`**: validados redirección a `/oauth/authorize`, consentimiento, retorno a `/auth/callback` con validación de `state`, `iss` (RFC 9207) y `nonce`, canje en `POST /oauth/token` (`200 OK`) e introspección real `POST /oauth/introspect` desde los microservicios (`notifications`, `gamification`, `profile`, `levels`, `activities` en `200 OK`, sin errores CORS/CSP).
- **Recarga completa F5 (`prompt=none`)**: validada la restauración silenciosa tras recargar la página (sin solicitar credenciales y conservando sesiones en memoria) con intercambio de código en `/auth/callback` y llamadas posteriores a `/api/*` en `200 OK`.
- **Roles de aplicación (`admin`, `instructor`, `user`)**:
  - Sin rol concedido en KronLearn, `/admin` redirige a `/forbidden` (`403`).
  - Con rol `Administrador` (`admin`), cargan `/admin` (política IA y cola de apelaciones `200 OK`) y `/autoria` (`200 OK`).
  - Con rol `Instructor` (`instructor`), carga `/autoria` (`/api/levels/api/v1/levels/catalog/authoring` → `200 OK`) y `/admin` redirige a `/forbidden`.
  - Con rol `Estudiante` (`user`), cargan `/cursos/catalogo` y `/api/levels/me` (`200 OK`), mientras `/autoria` y `/admin` redirigen a `/forbidden`.
- **Cierre de sesión (`end_session_endpoint`)**: cierre desde KronLearn vía `/oauth/logout` con `id_token_hint` y `post_logout_redirect_uri`, retorno a `/login`, bloqueo de restauración silenciosa al entrar en `/dashboard` y solicitud obligatoria de credenciales al reintentar el acceso SSO.
- **Revocación y suspensión inmediata**:
  - Al retirar el permiso de KronLearn desde `/account/` en KronIAM, la siguiente navegación SPA en la pestaña ya autenticada (`/challenges/me`) recibió `401 Unauthorized` inmediato desde el backend (introspección RFC 7662), falló la renovación (`POST /oauth/token` → `400`) y `errorInterceptor` redirigió automáticamente a `/login`.
  - Al suspender la cuenta desde la consola administrativa de KronIAM (`Estado: Suspendido`, trazado en `/console/audit/`), los intentos de reingreso OIDC fueron bloqueados de inmediato.
- **[`ROADMAP.md`](ROADMAP.md)**: cerrada la etapa de validación operativa local de KronIAM (restan 7 tareas hacia `v1.0.0`).

## [Sin publicar] — Cierre de etapa: higiene de ramas (`main`/`develop`), auditoría Markdown y `ROADMAP.md` único
> Verificado: solo permanecen las ramas `main` y `develop` (local y remoto), 53 archivos `.md` canónicos sin duplicados, `npx --yes kronforge validate .` (`PASS`, `0` errores, `0` advertencias) y `npx --yes kronforge score .`.

### Documentación, Hoja de Ruta y Gobernanza
- **[`ROADMAP.md`](ROADMAP.md)**: depurados todos los ítems resueltos (ya registrados en este `CHANGELOG.md`) dejando una única hoja de ruta limpia con las 8 tareas pendientes hacia `v1.0.0` (Etapas 1–3).
- **Auditoría completa de los 53 archivos `.md`**: actualizados [`RUNBOOK.md`](RUNBOOK.md) (46 tablas / 21 migraciones, tabla de los 4 jobs reales de CI y `KRONLEARN_E2E_URL=http://localhost:4200`), [`backend/shared/README.md`](backend/shared/README.md) (`KronIAMMock` en lugar de RS256), [`README.md`](README.md) (registro vía KronIAM OIDC + PKCE), [`PRIVACY.md`](PRIVACY.md) (`GAP-12`), [`db/README.md`](db/README.md) (`0001…0021` y `migrate_user_refs_to_kroniam.py`), [`frontend/README.md`](frontend/README.md), [`CONTRIBUTING.md`](CONTRIBUTING.md) (flujo `develop` / `main`) y los `README.md`, `AGENTS.md` y `docs/TECHNICAL.md` de los 10 microservicios para reflejar exclusivamente autenticación `KronIAM Bearer` (RFC 7662).
- **Higiene de ramas**: eliminadas todas las ramas temporales locales y remotas; todo el trabajo completado integrado en `develop` (solo permanecen `main` y `develop`).

## [Sin publicar] — Etapa 3 (parte 1): retiro definitivo del fallback RS256 y limpieza de módulos en `gamification`
> Verificado: Ruff (`backend db tests`), Bandit (`backend db`), `db/tests`, `backend/shared/tests` (`99/99`), `tests/e2e_http/test_kroniam_stub.py`, los 10 servicios FastAPI en verde y `kronforge validate` / `score`.

### Retiro definitivo del fallback RS256 y `PyJWT` (`backend/shared` + 10 servicios FastAPI)
- **`kronlearn-shared` `0.15.0`**: nuevo módulo `kronlearn_shared.security.testing` (`KronIAMMock`) para simular descubrimiento OIDC e introspección RFC 7662 en memoria; `AuthUser` se consolida en `kronlearn_shared.security.kroniam` (que además rechaza `token_type="refresh"` con `401` y falla cerrado con `503` sin credenciales KronIAM en cualquier entorno); se eliminan `kronlearn_shared/security/jwt.py` y la dependencia `PyJWT`.
- **10 microservicios FastAPI**: retirados `JWT_PUBLIC_KEY_PATH`, `JWT_PUBLIC_KEY`, `JWT_ALG`, `PyJWT` en `requirements.txt` y `backend/certificates/app/core/security/key_loader.py`; todas las fixtures unitarias y `backend/gamification/loadtest/make_tokens.py` migran a tokens opacos e introspección KronIAM (`KronIAMMock`).

### Limpieza interna en `backend/gamification`
- Renombrados `app/models/base_model.py` → `app/models/gamification.py`, `app/repositories/base_repository.py` → `app/repositories/points_repository.py` y `app/schemas/base_schema.py` → `app/schemas/gamification.py`, actualizando todas sus referencias y documentación.

## [Sin publicar] — Cierre Etapa 2: Playwright 49/49, ESLint 0 advertencias, `npm audit` prod en 0 y capturas KronIAM
> Verificado: Playwright E2E `49/49` (`a11y` tema claro/oscuro, teclado, notificaciones, gamificación, autoría y smoke), Vitest `51/51` (`149/149`), `typecheck`, `eslint --max-warnings=0` (`0` errores, `0` advertencias), `npm audit --omit=dev` (`0` vulnerabilidades), `ng build` (Browser + SSR) y `kronforge validate` / `score`.

### Frontend, Accesibilidad y Dependencias (`frontend/kronlearn-app`)
- **`ToastGlobalComponent`**: mantiene los contenedores `aria-live="polite"` / `aria-live="assertive"` en el DOM pero asigna `role="status"` y `role="alert"` únicamente al `.toast` visible, eliminando alertas vacías fantasma en el árbol de accesibilidad (y desbloqueando 3 pruebas E2E de Playwright).
- **ESLint 0 errores / 0 advertencias**: añadida estrategia `ChangeDetectionStrategy.OnPush` en `layout`, `profile`, `download`, `verify`, `chats`, `mis-certificaciones`, `fatigue-modal` y `loader`; corregida accesibilidad de backdrops modales (`role="presentation"`) en `dashboard.page.html` y `feedback-modal.component.html`; tipado estricto sin `any` en `coaching.api.ts`, `chats.page.ts`, `fatigue-modal.component.ts` y `fatigue-monitor.service.ts` (que ahora lee `sub` desde `UserStore` y ejecuta el intervalo fuera de `NgZone`).
- **Limpieza de vistas retiradas**: eliminados los directorios sin referencias `src/app/features/cursos/niveles/` y `src/app/features/cursos/resultado/` (retirados en Ciclo 4).
- **Unificación visual de acceso KronIAM y capturas**: aplicados estilos de tarjeta Playful (`.auth-card`) en `/login` y `/register`, enlace a recuperación en `/login`, actualización de leyendas en [`index.html`](index.html) y renovación de [`docs/screenshots/02-login.png`](docs/screenshots/02-login.png), [`03-registro.png`](docs/screenshots/03-registro.png) y [`04-recuperar-contrasena.png`](docs/screenshots/04-recuperar-contrasena.png).
- **Seguridad y CI**: `npm audit fix` actualiza `parse5` (`8.1.1`) y `hono` (`4.13.28`) dejando `npm audit --omit=dev` en **0 vulnerabilidades**; [`.github/workflows/kronlearn-ci.yml`](.github/workflows/kronlearn-ci.yml) endurece `npm run lint -- --max-warnings=0` y hace bloqueante `npm audit --omit=dev --audit-level=high`.

## [Sin publicar] — E2E HTTP sobre KronIAM (RFC 7662), Vitest 100 % en verde y CI de frontend
> Verificado: Vitest `51/51` archivos (`149/149` pruebas), `typecheck`, `lint` (`0` errores), `ng build` (Browser + SSR), Ruff (`backend db tests`), Bandit (`backend db`), `db/tests`, `backend/shared/tests` (`99/99`), `tests/e2e_http/test_kroniam_stub.py` y `kronforge validate` / `score`.

### E2E HTTP con introspección RFC 7662 (`tests/e2e_http/`)
- Nuevo servidor HTTP ligero [`tests/e2e_http/kroniam_stub.py`](tests/e2e_http/kroniam_stub.py) (biblioteca estándar) que expone `/.well-known/openid-configuration`, `/health/ready` y `POST /oauth/introspect` con autenticación HTTP Basic, emisión/revocación de tokens opacos y control de expiración `exp`.
- [`tests/e2e_http/run_gamification_privacy.py`](tests/e2e_http/run_gamification_privacy.py) y [`tests/e2e_http/run_arco_cascade.py`](tests/e2e_http/run_arco_cascade.py) dejan de generar claves RS256 locales (`JWT_PUBLIC_KEY_PATH`) y autentican los 10 servicios vía `KRONIAM_*` con pruebas explícitas de token desconocido (`401`), revocado (`401`) y expiración de caché acotada a `exp`.
- Nueva prueba HTTP real [`tests/e2e_http/test_kroniam_stub.py`](tests/e2e_http/test_kroniam_stub.py) integrada en CI.

### Frontend (`frontend/kronlearn-app`) y CI (`.github/workflows/kronlearn-ci.yml`)
- **`NotificationsStore`**: ejecuta el intervalo de sondeo (`60 s`) y el listener `visibilitychange` fuera de `NgZone` (`runOutsideAngular`, reingresando solo al refrescar), resolviendo el bloqueo de `ApplicationRef.isStable` / `fixture.whenStable()` y los 5 timeouts de `inbox.page.spec.ts`.
- **`CourseEditorPage`**: expone `minPreguntas` y `minLecciones` como getters para evitar el fallo de enlace vivo de Vite/esbuild en chunks compartidos de Vitest, y ajusta la aserción de vista previa sobre `.kl-editor__questions` / `.is-key`.
- Corrección de las specs `author.guard.spec.ts` (reinicio de `TestBed`), `cursos.api.spec.ts` (`beforeEach` HTTP), `init.page.spec.ts` (espera asíncrona entre consentimientos) y `notifications-panel.component.spec.ts` (lectura del nombre accesible `aria-label`).
- `.github/workflows/kronlearn-ci.yml` activa `npm run typecheck`, `npm run lint`, `npm run test:ci`, `ruff check backend db tests` y `tests/e2e_http/test_kroniam_stub.py` como gates de CI.

## [Sin publicar] — Consolidación de documentación (1 archivo por tema) y simplificación de carpetas `backend/`
> Verificado: Ruff, Bandit, `db` (14/14), `backend/shared` (99/99), los 10 servicios FastAPI en sus nuevas rutas, `docker compose config` y `kronforge validate` / `score` en verde.

### Estructura de `backend/`
- Se renombran todos los módulos en `backend/` quitando los afijos `kronlearn-` y `-service`: `activities`, `certificates`, `challenges`, `coaching`, `curriculum`, `evaluation`, `gamification`, `learner-profile`, `learning-paths`, `notifications` y `shared` (el paquete Python instalable sigue siendo `kronlearn_shared` para no romper imports).
- Actualizados todos los `Dockerfile`, `deploy/docker-compose.yml`, `.github/workflows/kronlearn-ci.yml`, `package.json`, `tests/e2e_http/run_gamification_privacy.py`, `pyproject.toml` y la documentación del ecosistema.

### Consolidación de archivos `.md` (de 66 a 53 archivos, 1 documento único por tema)
- **Nuevo [`ROADMAP.md`](ROADMAP.md)**: hoja de ruta única del proyecto (se retira la sección dispersa de roadmap en `backend/gamification/docs/TECHNICAL.md`).
- **Privacidad y cumplimiento unificados en [`PRIVACY.md`](PRIVACY.md)**: fusiona `docs/compliance/README.md`, `DATA_INVENTORY_AND_FLOWS.md` y `NORMATIVE_AND_GAP_MATRIX.md`; se elimina `docs/compliance/`.
- **Frontend unificado**: `frontend/docs/DESIGN_SYSTEM.md` se fusiona en `frontend/docs/TECHNICAL.md` y se elimina.
- **Limpieza de duplicados**: se eliminan los 10 archivos `.agents/skills/*/SKILL.md` redundantes (ya consolidados en el `AGENTS.md` de cada módulo) y las referencias rotas a `docs/QUALITY_GATES.md`.

## [Sin publicar] — Migración completa de autenticación a KronIAM (`blandskron/kroniam:1.1.0`)
> Verificado: disponibilidad de `blandskron/kroniam:1.1.0` en Docker Hub (`linux/amd64` y `linux/arm64`, digest `sha256:e330b80cc0d1c13a98dff80e30de6b070529bd4e477794b6deb729dfccbbfbbb`); Ruff y Bandit sin errores; `db` (14/14), `kronlearn-shared` (99/99), los 10 microservicios FastAPI en verde; frontend `typecheck`, `lint` (0 errores), specs de autenticación/KronIAM en Vitest y `ng build` (Browser + SSR) en verde; `docker compose config` y `kronforge validate` (`PASS`, 0 errores, 0 advertencias) + `kronforge score` (`88/100`, Nivel B).

### Infraestructura y Orquestación (`kroniam/` + `deploy/docker-compose.yml`)
- Se añade el kit oficial de integración `kroniam/` (`compose.yaml`, `app.toml`, `preparar.sh`, `kroniam.sh`, `kroniam.ps1`, `.gitignore`) sobre la imagen **`blandskron/kroniam:1.1.0`**, declarando los roles `admin`, `instructor` y `user`, el cliente SPA `frontend` (PKCE `S256`) y el cliente confidencial `api` (introspección RFC 7662).
- `deploy/docker-compose.yml` reemplaza el servicio `auth` y el volumen `jwt_keys` por el servicio `kroniam` (`read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`, healthcheck en `/health/ready`) y propaga `KRONIAM_SERVER_URL`, `KRONIAM_ISSUER`, `KRONIAM_RESOURCE`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET`, `KRONIAM_ALLOWED_ORGANIZATIONS` y `KRONIAM_ADMIN_SUBS` a los 10 microservicios FastAPI.
- `scripts/up.ps1` (`npm run up`) levanta KronIAM, registra `kroniam/app.toml`, genera `kroniam/app.env` y sincroniza los secretos OIDC en `.env`.

### Backend (`kronlearn-shared` + 10 microservicios FastAPI)
- Nuevo módulo `kronlearn_shared.security.kroniam`: introspección OAuth 2.0 RFC 7662 con descubrimiento dinámico (`/.well-known/openid-configuration`), caché acotado a `min(60s, exp)` indexado por SHA-256 del token, verificación estricta de `active`, `exp`, `iss` y `aud`/`resource`, rechazo de `subject_type` de servicio/agente en rutas humanas, aislamiento de roles por `organization` (`KRONIAM_ALLOWED_ORGANIZATIONS`) y asignación explícita de administradores globales por `sub` inmutable (`KRONIAM_ADMIN_SUBS`).
- `AuthUser` incorpora `organization`, `issuer` y `subject_type`; `create_internal_or_admin_dependency` y los 10 microservicios FastAPI migran a `create_auth_dependency` / `introspect_kroniam_token` (obligatorio en `APP_ENV=prod`).

### Integridad de Usuarios Existentes y Datos (`db/`)
- Migración reversible `0021_kroniam_user_identities` (`db/alembic/versions/0021_kroniam_user_identities.py` + `UserIdentityRecord` en `unified_schema.py` + SQL regenerado en `db/sql/`): crea `user_identities` con unicidad `(issuer, subject)`, `user_ref` y `legacy_user_ref` (nunca se enlaza por correo).
- Herramienta `db/scripts/migrate_user_refs_to_kroniam.py` (con `--dry-run`, detección de colisiones e idempotencia) para migrar atómicamente todas las referencias `user_ref` heredadas en `kronlearn_db` al UUID `sub` de KronIAM.

### Frontend (`frontend/kronlearn-app`)
- `KroniamService` implementa el flujo OpenID Connect Authorization Code + **PKCE `S256`** con WebCrypto, validación de `state`, `iss` (RFC 9207), `nonce`, `aud` y `exp`, registro mediante `prompt=create`, rotación estricta de `refresh_token` en memoria, restauración silenciosa tras F5 mediante `prompt=none` sobre la sesión SSO de KronIAM y cierre de sesión vía `end_session_endpoint` con `id_token_hint`.
- Nueva ruta `/auth/callback` (`AuthCallbackPage`), carga dinámica de configuración en `/kroniam-config.json` (generada en contenedor por `docker-entrypoint.d/40-kroniam-config.sh`), actualización de pantallas de acceso (`/login`, `/register`, `/forgot-password`, `/reset-password`), interceptores, `nginx.conf` (sin `/api/auth/`), `proxy.conf.json`, pruebas unitarias y mocks E2E de Playwright.

### Retiro de `backend/kronlearn-auth-service`
- Eliminación completa de `backend/kronlearn-auth-service/`, `frontend/kronlearn-app/src/app/features/auth/auth.api.ts`, dependencias Django en CI (`.github/workflows/kronlearn-ci.yml`) y todas las referencias obsoletas en arquitectura, runbook, seguridad, privacidad, cumplimiento y `.env.example`.

## [Sin publicar] — CI: job "DB & Backend Pytest Suites" en verde
> Verificado: el job completo del workflow, reproducido en un contenedor `python:3.12` con las mismas dependencias (FastAPI 0.165.2), pasa: Ruff, Bandit, `db`, `kronlearn-shared`, los 10 servicios y auth.

- Pruebas que fallaban detrás del paso de Ruff (el job se cortaba antes y no se veían):
  - `kronlearn-shared`: el payload de `test_course_tree_uses_a_single_level_state` incluye `best_score`, que el servicio siempre envía y el contrato declara.
  - `learner-profile`: el espía de `ProfileAIService._gateway` lo trata como `staticmethod` (lo que es), en lugar de usar `__func__` de un `classmethod`.
  - `notifications`: la prueba del registro de endpoints lee el esquema OpenAPI, como ya hacía gamificación. Desde FastAPI 0.163 los routers incluidos quedan en `app.routes` como `_IncludedRouter` y sus rutas no aparecen ahí.
- `zip()` con `strict=True` en `levels_service.py`, `question_bank.py`, `question_generation.py` y la migración `0017`. Las secuencias ya tenían el mismo largo por construcción, así que el resultado no cambia; si dejaran de coincidir, ahora falla de forma explícita en vez de truncar en silencio.

## [Sin publicar] — capturas de todos los flujos y presentación para GitHub Pages
> Verificado: capturas tomadas con Playwright sobre la app levantada con `npm run up` (estudiante de prueba y superusuario local); `index.html` revisado en navegador.

- `docs/screenshots/`: 45 capturas (escritorio 1440×900 y móvil 390×844) de acceso público, onboarding, cursos y lecciones, práctica, gamificación, comunidad, certificados, privacidad, tema oscuro, administración y autoría.
- README: sección "Recorrido por la Aplicación" con las capturas agrupadas por flujo.
- `index.html` en la raíz: página autocontenida que explica la aplicación con galería y visor de capturas, lista para GitHub Pages (`main` / raíz). `.nojekyll` evita que Pages procese el repositorio con Jekyll.

## [Sin publicar] — despliegue local con un solo comando y build de producción
> Verificado: `ng build --configuration production` y la imagen `frontend` compilan; `npm run up` levanta los 11 servicios sanos y el flujo registro → login → onboarding → dashboard funciona a través del proxy de nginx.

- frontend: `autoria/**` se renderiza en cliente (`app.routes.server.ts`). Caía en el prerender del comodín y rompía `ng build` y la imagen Docker por la ruta `autoria/:id`.
- `npm run up` (`scripts/up.ps1`): crea `.env` desde `.env.example` si falta y genera los secretos locales (`INTERNAL_API_KEYS` por servicio, cifrado, `SECRET_KEY`, firma de certificados y superusuario). Un `.env` existente no se sobrescribe. Se detiene con error si `docker compose` falla o si un servicio no queda sano, en lugar de anunciar que todo está listo.
- frontend: se registra el locale `es` en `app.config.ts`. El foro y el historial de evaluaciones formatean fechas con `'es'` y sin esos datos fallaban con `NG02100` y no se mostraban.
- `npm run down` y `npm run logs`. `.env.example` documenta `SECRET_KEY`, `CERT_SIGNING_SECRET` y `KRONLEARN_ADMIN_*`.
- README y RUNBOOK: el superusuario no tiene contraseña generada en los logs; se crea solo con las tres variables `KRONLEARN_ADMIN_*`.

## [Sin publicar] — frontend: design system "Playful" (marca inspirada en Duolingo y Busuu)
> Verificado: `typecheck` y `eslint` sin errores; Playwright 43/49 (los 6 fallos se reproducen igual en `HEAD`). `ng test` (13 fallos) y `npm run build` (`autoria/:id` sin `getPrerenderParams`) fallan igual en `HEAD`. Sin cambios de backend.

### Tokens y tema
- Paleta nueva en `primitives.css` (verde de marca `#58CC02`, azul, amarillo XP, naranja racha, rojo, morado IA, neutros gris/tinta); tipografía Nunito cargada en `index.html`. El tema claro pasa a ser el predeterminado (`ThemeService`) y el oscuro usa fondo tinta.
- `semantic.css` define acentos con texto legible (`--accent-*-fg`), labios 3D (`--accent-*-lip`) y tintes; se agregan las variables que el código usaba sin definir. `tokens.dtcg.json` refleja la paleta.
- Botones 3D globales (`.btn` y variantes), tarjetas "chunky", barras de progreso gruesas y foco visible con `--focus-color`.

### Componentes
- Nuevos: `kl-stat-pill` (racha, XP, gemas, vidas) y `kl-mascot-bubble` (Kroni con globo de diálogo). Rediseñados: `kl-button`, `kl-badge`, `kl-bento-card`, `kl-progress-tracker` (`tone`), `kl-state-view` (con Kroni), `kl-form-field` y `kl-learning-path` (ruta en zigzag).
- Kroni, la ilustración principal y los íconos de materias y medalla se redibujan con la paleta nueva.

### Vistas
- Navegación: barra lateral en escritorio, barra superior con XP y avisos, y pestañas inferiores en móvil.
- Dashboard reescrito (de ~2300 a ~600 líneas de CSS) sobre tokens; chat del tutor, preguntas, mis certificaciones, 404, toasts y modal de fatiga rediseñados. El resto de vistas migra colores fijos a tokens semánticos y funciona en ambos temas.
- Se retiran textos heredados de liderazgo (dashboard y atajos del chat).

### Correcciones
- El panel de notificaciones ya no se cierra al hacer clic dentro de él; sus botones y enlaces tienen nombre accesible completo (la suite de notificaciones pasa entera).
- Contraste AA en ambos temas (axe) para enlaces de paginación, insignias y avisos.

## [Sin publicar] — notifications: Ciclo 4 de la auditoría (catálogo de eventos completo)
> Entregado sin ejecutar: las pruebas quedan para Docker, vitest y Playwright. Sin migraciones.

### Criterio
- Se avisa de lo que ocurre sin que la persona esté presente o lo decide otra persona (un reto, la decisión de un instructor, una racha perdida). Lo que la persona acaba de hacer ya lo ve en pantalla: completar un curso de blueprint o registrarse no generan aviso.

### kronlearn-shared 0.14.0 (contrato de notificaciones 2.0.0)
- `NotificationTypeLiteral` queda con los seis tipos que tienen emisor: `challenge_received`, `challenge_status`, `badge_awarded`, `streak_lost`, `certificate_review_requested` y `certificate_review_decided`. Cada uno tiene un único emisor en `NOTIFICATION_TYPES_BY_ISSUER` (`levels` para la revisión de certificados).
- Se retiran nueve tipos sin emisor (`RETIRED_NOTIFICATION_TYPES`: `system`, `coaching_feedback`, `challenge_sent`, `level_approved`, `points_awarded`, `module_completed`, `course_designed`, `evaluation_ready`, `route_adapted`): enviarlos responde `422`; los avisos ya guardados con esos tipos se siguen leyendo con la etiqueta "Aviso".
- `THIRD_PARTY_REF_KEYS` agrega `reviewer_ref` y `student_ref` (también en `retention_manager.py`).

### learning-paths
- `app/services/notifier.py`: abrir o reabrir una revisión de certificado avisa al autor del curso (sin nombre ni `user_ref` del estudiante); aprobarla o rechazarla avisa al estudiante con el comentario o el código del certificado. Salen después de responder (`BackgroundTasks`) con `idempotency_key` por revisión y estado y se reintentan; si notifications falla, la revisión y el certificado quedan igual.
- `CertificateReviewService.request` y `.reject` pasan a ser asíncronos; `POST /levels/evaluate` y las rutas de revisión reciben `BackgroundTasks`.

### Otros servicios y documentación
- auth: se retira la promesa del aviso de bienvenida y `NOTIFICATIONS_URL`, que no se usaba.
- `ARCHITECTURE.md`: learning-paths se suma a los emisores de notifications.

### Frontend
- Etiquetas, íconos y destinos de los tipos nuevos: revisión pendiente → `/autoria/revisiones`; decisión del instructor → `/mis-certificaciones`. `NotificationType` refleja el contrato 2.0.0.

### Pruebas
- shared: cada tipo tiene un único emisor y los tipos retirados se rechazan. notifications: emisor `levels`, tipos retirados (`422`) y `reviewer_ref` prohibido. learning-paths: avisos de abrir, rechazar, reabrir y aprobar una revisión validados contra el contrato, sin datos del estudiante para el autor, y una revisión que se resuelve aunque notifications esté caído. Playwright: decisión del instructor que lleva a "Mis certificados" y aviso al instructor que lleva a sus revisiones.

## [Sin publicar] — notifications: Ciclo 3 de la auditoría (experiencia en el frontend)
> Entregado sin ejecutar: las pruebas quedan para vitest y Playwright. Sin cambios de backend ni migraciones. Borrar del repositorio `frontend/kronlearn-app/src/app/features/notifications/mark-all/` (la ruta redirige a la bandeja).

### Frontend
- `NotificationsStore`: conteo real de no leídas (`GET /me/unread-count`), consulta cada 60 s solo con la pestaña visible y al volver a ella, y tras cambios de XP. Un error conserva el último valor (nunca 0). Marcar una o todas es optimista y se revierte con un aviso de error.
- Campana: contador "99+", nombre accesible con el total ("Notificaciones, 35 sin leer"), región viva que anuncia avisos nuevos y panel propio (`NotificationsPanelComponent`): diálogo con foco atrapado (`cdkTrapFocus`) que vuelve a la campana con Escape, estados de carga, vacío y error con `kl-state-view`, acciones con el texto del aviso para lectores de pantalla y enlace "Ver todas las notificaciones". Solo tokens semánticos: correcto en tema claro y oscuro.
- Bandeja (`/notifications/inbox`): pestañas WAI-ARIA "Todas" y "No leídas", grupos Hoy, Ayer y Anteriores, fechas relativas en `es-CL`, "Cargar más", `kl-button` y `kl-state-view`, íconos `lucide` en vez de emojis; se retira el CSS heredado de Tailwind.
- `presentation.ts`: destino de cada tipo (retos → `/challenges/me`, rango y racha → `/gamification/points`) desde un mapa fijo, nunca desde el payload; texto nunca vacío para avisos antiguos.
- El menú móvil lleva a la bandeja con el contador. Se retira la pantalla "Marcar todas" y los estilos del panel anterior en el topbar.

### Pruebas
- Vitest: `NotificationsStore`, `presentation`, panel y bandeja.
- Playwright: `e2e/notifications.spec.ts` (35 no leídas, reversión ante fallo, foco, marcar todas con historial, navegación desde un aviso, aviso nuevo en menos de un minuto) y `a11y.spec.ts` con la bandeja, la pestaña "No leídas" y el panel abierto en tema claro y oscuro. `mock-platform.ts` simula notifications con estado (`FakeNotifications`).

## [Sin publicar] — notifications: Ciclo 2 de la auditoría (servicio robusto, idempotente y observable)
> Entregado sin ejecutar: las pruebas quedan para Docker, vitest y Playwright. Migración `0020_notifications_reliability` (no destructiva). Borrar del repositorio `backend/kronlearn-notifications-service/app/utils/common.py` (reemplazado por `app/core/database.py`). `db/sql/` regenerado hasta `0020`.

### Cambios que requieren configuración
- notifications ya no acepta tokens `IA_*_TOKEN`: los emisores necesitan `INTERNAL_API_KEYS` (idealmente `gamification:…`, `challenges:…` y `profile:…`). Un emisor identificado solo envía sus tipos (`NOTIFICATION_TYPES_BY_ISSUER`); una entrada sin prefijo sigue enviando cualquiera.
- En `APP_ENV=prod` notifications no arranca sin `INTERNAL_API_KEYS` y apaga `/docs`.

### kronlearn-shared 0.13.0 (contrato de notificaciones 1.1.0)
- `NotificationSendContract.idempotency_key`, `NotificationOutContract.read_at`, `NotificationUnreadCountContract`, `NotificationsMarkAllReadContract`, `NOTIFICATION_TYPES_BY_ISSUER` y la ruta `unread_count`.
- `send_notification` reintenta errores transitorios cuando el aviso trae `idempotency_key`.

### notifications 1.1.0
- `/send` idempotente por `(issuer, user_ref, idempotency_key)`: `201` al crear, `200` con el aviso existente al repetir (también bajo carrera). Registra el emisor y responde `403` si no puede enviar ese tipo.
- `GET /me` lista leídas y no leídas por defecto (`only_unread=false`) con `unread_count`; nuevo `GET /me/unread-count`. `PATCH /{notification_id}/read` devuelve el aviso con `read_at` o `404`; `POST /mark-all-read` devuelve `{updated}`.
- Se retiran `GET /me/latest` (borraba datos en un GET) y `GET /me/unread` (duplicado): no tenían consumidores.
- Errores con `ErrorResponse`, `/metrics` (`kronlearn_notifications_sent_total`, `kronlearn_notifications_marked_read_total`), sesión perezosa con `pool_pre_ping`, `lifespan` que libera el engine, transacciones en el servicio y credenciales de BD escapadas.
- `HEALTHCHECK` contra `/ready` (falla ante un 5xx); se quita `requests`. Compose: `APP_ENV` y `METRICS_TOKEN`, sin variables ajenas ni tokens `IA_*`.
- Pruebas por área (`conftest.py`): emisores, idempotencia, lectura y propiedad, operación (errores, métricas, readiness, producción) y una prueba concurrente opcional en PostgreSQL (`KRONLEARN_TEST_POSTGRES_URL`).

### Base de datos
- `0020_notifications_reliability`: `issuer`, `idempotency_key`, `read_at`, índice único de idempotencia, índice `(user_ref, is_read, created_at)` en lugar de `ix_notifications_user_ref`, `user_ref` a 128 y valores por defecto en `is_read` y `created_at`.
- `retention_manager.py`: purga avisos leídos (90 días) y no leídos (180 días). `--scrub-notification-refs` limpia a mano los `user_ref` de terceros de avisos antiguos (irreversible; no corre con la purga).

### Emisores y frontend
- gamification (`badge:<código>`, `streak-lost:<fecha>`) y challenges (`challenge:<id>:received`, `challenge:<id>:<estado>`) envían `idempotency_key` y reintentan.
- Topbar: el contador de la campana usa `unread_count` del servicio (ya no se limita a 20) y la lista muestra también los leídos. `NotificationsApi` tipa las respuestas nuevas.

### Cierre de pendientes
- challenges deja de copiar el texto libre del retador en el aviso: vive solo en el reto, cuya supresión ya lo redacta. Ningún dato de un usuario suprimido queda en avisos de otras personas (salvo los antiguos, que limpia `--scrub-notification-refs`, ahora también sobre el texto del retador).
- `db/sql/schema_up.sql` y `schema_down.sql` regenerados hasta `0020` (`db_manager.py export-sql`, sin conexión).

## [Sin publicar] — notifications: Ciclo 1 de la auditoría (contrato compartido y privacidad)
> Entregado sin ejecutar: las pruebas quedan para Docker, vitest y Playwright. Sin migraciones. Borrar del repositorio `backend/kronlearn-notifications-service/app/models/animal.py`, `backend/kronlearn-notifications-service/app/api/health/` y `backend/kronlearn-notifications-service/.agents/`. En el frontend, borrar `frontend/kronlearn-app/src/app/shared/components/motivational-modal/`: no lo usaba ninguna vista y dependía del endpoint de arquetipos retirado, por lo que rompe `ng build`.

### kronlearn-shared 0.12.0
- `kronlearn_shared.contracts.notifications` (1.0.0): `NotificationSendContract`, `NotificationPayloadContract` (`message` obligatorio de 1–280 caracteres, 4 KB como máximo, sin `user_ref` de terceros), `NotificationOutContract`, `NotificationsPageContract` (`unread_count`), `NotificationTypeLiteral`, `NOTIFICATIONS_ENDPOINTS`, `notifications_url` y `sanitize_notification_payload`.
- `kronlearn_shared.http.send_notification`: envío común del contrato, sin reintentos.

### notifications
- `/send` valida con el contrato compartido: `422` sin `message`, con payload de más de 4 KB, `user_ref` de más de 128 caracteres o claves con `user_ref` de terceros. `type` pasa a ser obligatorio.
- `GET /me` y la exportación ARCO sanean los avisos antiguos: nunca devuelven `from_user` ni `actor_ref`.
- Las páginas de avisos informan `unread_count` total.
- Se retira el código de arquetipos animales (tablas inexistentes), el segundo `/health` sin montar y las dependencias de seguridad sin uso. Licencia MIT en el Dockerfile.
- Pruebas con `conftest.py` común: contrato (`422`), avisos antiguos saneados, propiedad, `unread_count` y registro de rutas.

### Emisores y consumidores
- challenges: los avisos llevan un `message` legible y el handle seudonimizado del otro participante (`challenger_handle`, `actor_handle`, `winner_handle`). Cierre del duelo con el resultado para quien recibe el aviso.
- gamification: `badge_awarded` y `streak_lost` se validan y se envían con el contrato compartido.
- learner-profile: rutas ARCO de notifications desde `notifications_url`.
- Frontend: `models.ts` refleja el contrato (`NotificationsPage`, `unread_count`, payload sin `any`); se retiran `send()` y `getMotivationalAnimal()` de `NotificationsApi`; la bandeja no deja vacío el texto de los avisos antiguos de retos.

### Pendiente
- Los avisos antiguos conservan `from_user`/`actor_ref` en la tabla (no se muestran ni se exportan). Resuelto en el Ciclo 2 con `retention_manager.py --scrub-notification-refs` (manual, irreversible).

## [Sin publicar] — Limpieza de documentación
> Solo documentación. Sin cambios de código ni de esquema.

- Cada módulo queda con `README.md`, `AGENTS.md` y `docs/TECHNICAL.md`. Las reglas de `.agents/skills/*/SKILL.md` y los criterios de `docs/QUALITY_GATES.md` pasan a secciones del `AGENTS.md` de su módulo ("Al modificar el módulo" y "Criterios de aceptación").
- Se corrigen documentos desactualizados: learning-paths (sin tokens `IA_LEVELS_TOKEN` ni `generate-next`; catálogo y revisiones), evaluation (`generate-level` reemplazado por la ruta interna), learner-profile (sin eventos `profile.*` ni `update-from-ia`), auth (sin `IA_AUTH_TOKEN`), frontend (sesión en memoria, rutas de autoría y catálogo, Vitest y Playwright), `db/` (19 migraciones), `PRIVACY.md` (sin `ai_traces`), `CONTRIBUTING.md` (ruta `db/alembic`, flujo directo a `main` hasta la versión estable) y la matriz de cumplimiento (estado actual de GAP-01…GAP-12).
- Fusiones: el catálogo de tablas de `db/docs/TECHNICAL.md` queda solo en `DATA_SCHEMA.md`; `frontend/docs/FRONTEND_ARCHITECTURE.md` en `frontend/docs/TECHNICAL.md`; el registro de riesgos y el checklist de cumplimiento en `docs/compliance/README.md`; `deploy/README.md` en `RUNBOOK.md`; la nota de tipografías en el `TECHNICAL.md` de certificates; `GOVERNANCE.md` y `SUPPORT.md` en `CONTRIBUTING.md`.
- Los adaptadores de Copilot y Cursor dejan de citar `.kronforge/packs/`, que no existe.

## [Sin publicar] — learning-paths: pendientes de los Ciclos 3 y 5
> Entregado sin ejecutar. Sin migraciones.

### Regeneración de preguntas de respaldo (pendiente del Ciclo 3)
- `POST /api/v1/levels/internal/questions/regenerate` (identidad `ops`, `QUESTION_REGEN_ALLOWED_SERVICES`) y `python -m app.scripts.regenerate_questions`: vuelven a pedir a evaluation las preguntas de los niveles de respaldo que nadie rindió ni aprobó. Los niveles ya rendidos conservan las preguntas con que se corrigieron; el curso recalcula su origen y, si deja de ser solo de plantillas, vuelve a certificar (D4). Idempotente. Métrica `question_regenerations_total{outcome}`.

### Lectura de las lecciones del catálogo (límite del Ciclo 5)
- El estudio de autoría tiene "Lectura de la lección (Markdown)" y minutos estimados por lección, con vista previa renderizada.
- Al inscribirse, learning-paths envía a activities una lectura por lección (la del autor o sus objetivos); el estudiante la ve en el workspace como en los cursos de blueprint. Si activities falla, la inscripción sigue y `/levels/internal/sync/retry` reenvía la lectura.

### Pruebas
- learning-paths: regeneración (permisos, niveles rendidos intactos, curso que vuelve a certificar, idempotencia), lectura enviada a activities al inscribirse y reintento tras un fallo.
- Frontend: el estudio envía la lectura y los minutos (acotados) y la vista previa la muestra; el e2e del catálogo verifica que la lectura del instructor aparece en el workspace del estudiante.

## [Sin publicar] — learning-paths: Ciclo 5 de la auditoría (catálogo y autoría)
> Entregado sin ejecutar: las pruebas quedan para Docker, vitest y Playwright. Migración `0019_learning_paths_catalog` (no destructiva). Borrar del repositorio `frontend/kronlearn-app/src/app/features/admin/course-authoring-studio.component.ts`.

### learning-paths 3.1.0
- **Catálogo con versiones:** el instructor (`AUTHORING_ROLES`) escribe un borrador libre; publicar valida el contenido (10 preguntas completas por lección, clave entre las opciones) y congela una versión inmutable. Volver a publicar crea otra versión; archivar retira el curso del catálogo; un borrador nunca publicado se puede borrar.
- **Inscripción:** el estudiante recibe una copia propia de la versión vigente (`source=catalog`, opciones barajadas). Editar y republicar no altera su progreso ni sus intentos; quien se inscribe después recibe la versión nueva.
- **Certificado con revisión del instructor (D1):** un curso de catálogo con 10 lecciones o más da puntos y, al completarlo con el criterio D3, abre una revisión. Aprobar emite el certificado con la identidad `levels:`; rechazar exige un comentario que el estudiante ve, y la revisión se reabre si vuelve a aprobar una lección. Los cursos de catálogo con menos lecciones son de práctica.
- Se retira `POST /api/v1/levels/courses` (autoría propia): los cursos de autoría existentes siguen como práctica.
- Privacidad: exportación y supresión de inscripciones y revisiones; los cursos de catálogo de un instructor suprimido se conservan con autor `erased`.
- Métricas `catalog_publications_total{action}`, `catalog_enrollments_total` y `certificate_reviews_total{outcome}`.

### kronlearn-shared 0.11.0
- `CourseSourceLiteral` incluye `catalog`; `CertificateReviewLiteral`; `CourseTreeContract.certificate_review` y `certificate_review_note`; `EvaluateLevelResultContract.certificate_review`.

### Base de datos
- `0019_learning_paths_catalog`: `catalog_courses`, `catalog_course_versions`, `catalog_enrollments` y `certificate_reviews` (también en `models/unified_schema.py`).

### Frontend
- **Autoría** (`/autoria`, instructores y administradores): lista de cursos con estado, versión, inscritos y revisiones; estudio con varias lecciones (agregar, ordenar, eliminar), preguntas con la respuesta correcta elegida en un grupo de radios, lista de lo que falta para publicar y vista previa como la verá el estudiante (clave opcional). Se retira el antiguo "Estudio de Creación Asistida" de la consola de administración, que creaba un curso de práctica personal en lugar de publicar.
- **Revisiones** (`/autoria/revisiones`): aprobar o rechazar (con comentario) los certificados pendientes.
- **Catálogo** (`/cursos/catalogo`): cursos publicados con sus lecciones e "Inscribirme"; enlace desde Mis cursos.
- El workspace, Mis cursos, Mis certificaciones y el resultado del cuestionario muestran el certificado en revisión o rechazado (con el comentario del instructor).

### Pruebas
- learning-paths: versiones y copias fijas para los inscritos, permisos entre autores, archivo y borrado, revisión del certificado (pendiente, rechazo con comentario, reapertura, fallo del emisor, aprobación sin el JWT del estudiante), privacidad y lo que falta para publicar. Las pruebas que usaban la ruta retirada crean los cursos de práctica directamente en la base.
- db: 19 revisiones, 50 `CREATE TABLE` y rollback de `0019`. shared: contrato de revisión.
- Frontend: estudio, revisiones, catálogo, `AuthorGuard` y mapeo; e2e "el instructor publica, el estudiante se inscribe y lo completa", aprobación de un certificado y axe en autoría, revisiones y catálogo.

## [Sin publicar] — learning-paths: Ciclo 4 de la auditoría (una experiencia de aprendizaje accesible)
> Entregado sin ejecutar: las pruebas quedan para correrse con vitest y Playwright. Solo frontend. Borrar del repositorio `frontend/kronlearn-app/src/app/features/cursos/niveles/` y `frontend/kronlearn-app/src/app/features/cursos/resultado/`.

### Recorrido único
- **Mis cursos** se rehace con el Design System: cada curso es un enlace real al workspace (un solo control por tarjeta), con avance, estado y condición (certificable, práctica o preguntas de respaldo) tal como los envía learning-paths; estados de carga, error con Reintentar y vacío con `kl-state-view`. Ya no recalcula estados en el navegador.
- **Workspace** es la única vista de curso: abre la primera lección pendiente (o la pedida con `?nivel=` al repasar), muestra el estado de cada lección (Aprobada, En curso, Disponible, Bloqueada) y, en una bloqueada, el motivo junto al botón de evaluar, que queda deshabilitado. Al completar el curso celebra y ofrece el certificado (o explica por qué no hay).
- Se retiran las vistas antiguas de niveles y de resultado: `/cursos/:id/niveles` redirige al workspace y `/cursos/niveles/:id/resultado` a Mis cursos. El resultado ya no viaja en la URL.

### Cuestionario accesible
- Una pregunta por pantalla como grupo de radios nativo (`fieldset` + `legend`, `role="radiogroup"`), con barra de progreso, botón Anterior y foco en cada enunciado.
- Los errores se muestran en la vista: falta de respuesta junto a la pregunta (`role="alert"`) y fallos de envío con `kl-state-view` (Reintentar solo cuando sirve; el enfriamiento y los bloqueos se explican sin reintento). Las respuestas se conservan.
- El resultado (aprobado, no aprobado o curso completado) se muestra en un diálogo modal con foco atrapado; Escape lo cierra y devuelve el foco. Desde ahí: continuar con el curso, repasar la lección o abrir el certificado (el código viaja como `state`, no en la URL).
- Estilos con tokens del Design System (tema claro y oscuro); las páginas de cursos ya no anidan un segundo `<main>`.

### Pruebas
- vitest: cuestionario (radios, progreso, error, volver atrás, aprobado, curso completado, reintento), workspace (lección inicial, bloqueo con motivo, `?nivel=`, cierre del curso) y Mis cursos (enlaces, error y vacío).
- Playwright: recorrido completo con teclado de la lista al certificado, trampa de foco del diálogo y axe sin violaciones serias en lista, workspace, cuestionario y resultado (tema claro y oscuro). Los e2e existentes usan los radios y el botón "Enviar respuestas".

## [Sin publicar] — learning-paths: Ciclo 3 de la auditoría (banco de preguntas real)
> Entregado sin ejecutar: las pruebas quedan para correrse en Docker y CI. Sin migraciones. Borrar del repositorio la carpeta `frontend/kronlearn-app/src/app/features/evaluation/generate-level/`.

### learning-paths
- **Preguntas escritas por evaluation:** al materializar, cada nivel pide 10 preguntas sobre su título y objetivos (concurrencia limitada, tiempo por petición y presupuesto total). Solo se aceptan preguntas de 4 opciones que cumplen el contrato, y se barajan.
- **Respaldo marcado (D4):** lo que falta se completa con plantillas; cada nivel queda `llm`, `mixed` o `template` y el curso expone `question_source`. Un curso solo de plantillas es de práctica (sin puntos ni certificado) y la corrección lo explica.
- **Materialización concurrente:** si dos peticiones crean el mismo curso, la segunda devuelve el de la primera.
- Métrica `kronlearn_learning_paths_level_questions_total{source}`; configuración `QUESTION_GENERATION_*`.

### evaluation
- `POST /api/v1/evaluation/generate-level` (JWT, público) se reemplaza por `POST /api/v1/evaluation/internal/questions/generate`, solo para el servicio `levels`.
- Sin modelo, o al vencer `QUESTION_GENERATION_TIMEOUT_SECONDS`, responde `source=fallback` sin preguntas; se retiran las plantillas genéricas que marcaban siempre la primera opción como correcta. Las preguntas repetidas se descartan.

### kronlearn-shared 0.10.0
- `contracts.evaluation`: `QuestionGenerationRequestContract`, `GeneratedQuestionContract`, `QuestionGenerationResultContract`, `EVALUATION_ENDPOINTS`, `evaluation_url`.
- `CourseTreeContract.question_source` (opcional).

### Frontend
- Se retira la página suelta "Generar Nivel" (sus preguntas no se guardaban en ningún curso); `/evaluation/generate-level` redirige a Mis cursos.
- Mis certificaciones distingue los cursos de práctica por preguntas de respaldo.

### Pruebas
- learning-paths: preguntas de evaluation con la clave `levels:` y sin datos del estudiante, curso solo de plantillas no certificable, niveles mixtos, presupuesto de tiempo agotado y conversión de preguntas.
- evaluation: ruta interna (401, 403, 404 de la antigua) y deduplicado. shared: validación del contrato. Frontend: mapeo, Mis certificaciones y e2e del Ciclo 3.

## [Sin publicar] — learning-paths: Ciclo 2 de la auditoría (datos, consistencia y resiliencia)
> Entregado sin ejecutar: las pruebas quedan para correrse en Docker y CI. **Requiere aprobación humana** para la migración `0018_learning_paths_consistency` (borra `rubrics` y `rubric_criteria`). Después de aplicarla, ejecutar una vez `python -m app.scripts.complete_courses` en levels.

### Datos (migración `0018`)
- `course_levels`: renumera los órdenes repetidos y crea la unicidad `(course_id, order_index)`.
- `user_level_progress.status`: vocabulario cerrado `in_progress`/`passed` con restricción CHECK.
- Nueva tabla `level_attempts` (historial de intentos): enfriamiento compartido entre réplicas y exportación y supresión ARCO.
- `courses.sync_status` (`synced`, `pending`, `failed`).
- Se retiran `rubrics`, `rubric_criteria` y la clave foránea de `course_levels.rubric_id`: la rúbrica vive en el blueprint de curriculum y evaluation la recibe en cada petición; learning-paths deja de escribir SQL directo en tablas ajenas.

### learning-paths
- **Lecturas sin escrituras:** `GET /levels/me` y `GET /levels/{id}/questions` ya no completan cursos ni preguntas. El completado ocurre al materializar; `app/scripts/complete_courses.py` deja al día los cursos antiguos una vez.
- **Identidad del curso:** `POST /levels/courses/materialize` recibe solo `{course_id}`, pide el blueprint a curriculum con el JWT del estudiante y crea el curso con el mismo id. Es idempotente (201 al crear, 200 si ya existía) y el navegador ya no puede alterar el blueprint.
- **Sincronización con activities:** usa los contratos `ActivityBatchSyncIn`/`GlossaryBatchSyncIn`, el cliente interno con reintentos y deja el payload pendiente y `sync_status` hasta confirmarse; `POST /levels/internal/sync/retry` (clave `ops:`) reenvía los fallidos.
- **Certificados** por el cliente interno con `CertificateCreateContract` y reintentos (la emisión es idempotente).
- **Arquitectura:** `levels_service.py` (819 líneas) se divide en `course_builder`, `question_bank`, `activities_sync`, `evaluation` y `progress`.

### kronlearn-shared 0.9.0 (sin cambio de versión)
- `CURRICULUM_ENDPOINTS` + `curriculum_url` (ruta del blueprint de un curso del estudiante).

### Frontend
- El generador de cursos envía solo `{course_id}` al activar el curso.

### Pruebas
- learning-paths: materialización por id (idempotente, sin blueprint del cliente, 404), sincronización fallida y reintento por `ops`, lecturas sin escrituras y completado único, certificación con historial de intentos exportado.
- db: renumerado, estado cerrado y unicidad de `0018`. curriculum: contrato del proveedor de `course_me`. Frontend: el generador envía solo el id.

## [Sin publicar] — learning-paths: Ciclo 1 de la auditoría (contratos y plataforma)
> Entregado sin ejecutar: las pruebas quedan para correrse en Docker y CI. Sin migraciones. Requiere reconstruir todas las imágenes (`kronlearn-shared` 0.9.0) y que `INTERNAL_API_KEYS` incluya `levels:` y `curriculum:`.

### kronlearn-shared 0.9.0
- Contrato `learning_paths`: árbol de cursos con un estado único por nivel, resumen de progreso, referencia mínima de curso, resultado de evaluación, aprobación interna y `LEARNING_PATHS_ENDPOINTS` + `learning_paths_url`.
- `AvailableChallengesContract.courses` pasa de diccionarios libres a `CourseRefContract`.

### learning-paths 3.0.0
- `GET /levels/me` devuelve `CourseTreeContract` con `state`, mejor puntaje, origen, si certifica, `completed_at` y `certificate_code`.
- Nuevo `GET /levels/me/summary` (solo conteos, sin escrituras).
- `POST /levels/internal/levels/{level_id}/approve` reemplaza a `generate-next`: solo `curriculum`, valida que el nivel sea del estudiante, es idempotente, no otorga puntos y registra servicio y revisor.
- Se retiran `GET /certificaciones` y la aceptación de `IA_LEVELS_TOKEN` e `IA_CURRICULUM_TOKEN`; la sincronización con activities firma con `levels:`.
- Plataforma: `ErrorResponse` compartido, `APP_ENV`, `/docs` oculto en producción y `/metrics` (cursos, intentos, enfriamientos, certificados y aprobaciones).

### Consumidores
- **curriculum:** aprueba con la ruta registrada, su clave `curriculum:` y el revisor.
- **activities:** el resumen de progreso usa `/levels/me/summary`; `modules_completed` (que repetía los niveles) pasa a `courses_completed`.
- **challenges:** devuelve solo `course_id`, `title` y `topic` de cada curso.
- **Frontend:** `CursosApi` lee `/levels/me` y deriva el modelo de vista; Mis certificaciones abre el diploma por `certificate_code` (ya no empareja por título) y distingue cursos de práctica; los retos usan la referencia mínima.
- **nginx y compose:** se quita la regla de `generate-next` (la nueva ruta cae en `/internal/`); levels recibe `APP_ENV` y `METRICS_TOKEN` y deja `IA_LEVELS_TOKEN`.

### Pruebas
- shared: registro y validación de los contratos nuevos.
- learning-paths: árbol con estado, resumen, retiro de rutas, aprobación interna (sin clave, otro servicio, otro estudiante, idempotencia, métricas) y contrato del proveedor.
- curriculum (ruta, clave y revisor), activities (resumen) y challenges (referencia mínima).
- Frontend: `CursosApi`, Mis certificaciones y workspace con el contrato; Playwright de Mis certificaciones sin `/certificaciones`.

## [Sin publicar] — learning-paths: Ciclo 0 de la auditoría (integridad de certificados)
> Entregado sin ejecutar: las pruebas quedan para correrse en Docker y CI. La migración `0017` es de datos (no destructiva) y conviene aplicarla en una ventana tranquila.

### Decisiones aplicadas (valores por defecto de la auditoría)
- **D1:** solo instructores y administradores crean cursos; esos cursos son de práctica (sin puntos ni certificado) hasta el catálogo del Ciclo 5. Solo los cursos materializados desde un blueprint certifican.
- **D2:** 3 intentos por hora y nivel (`LEVEL_ATTEMPTS_PER_HOUR`).
- **D3:** certificado con 10 lecciones de 10 preguntas, todas aprobadas y promedio ≥ 70 % (`CERTIFICATE_MIN_AVERAGE`), sin la "aprobación de rúbrica" que evaluaba un texto redactado por el servicio.
- **D4:** las preguntas de plantilla se conservan como respaldo, ahora con opciones barajadas.

### learning-paths
- `POST /levels/courses` exige rol (`AUTHORING_ROLES`), valida que la clave exista entre las opciones y que `order_index` no se repita, y marca el curso como `authoring`.
- Las opciones se barajan al crear cada pregunta; la migración `0017` rebaraja las existentes y marca el origen de cada curso.
- `GET /levels/{id}/questions` ya no envía la pista; `POST /levels/evaluate` devuelve `question_results` (acierto y explicación, sin la letra) y `certifiable`, rechaza respuestas a preguntas de otro nivel (422) y aplica enfriamiento (429 `attempt_cooldown` con `Retry-After`).
- Errores con código (`level_locked`, `level_forbidden`, `level_not_found`, `duplicate_answer`, `unknown_question`, `empty_blueprint`).
- La materialización guarda los `learning_outcomes` y el `course_id` del blueprint.

### Frontend
- El modal de reprobación muestra solo datos del servidor: puntaje, umbral, comentario y las preguntas falladas con su explicación. Se eliminan fortalezas, porcentajes y probabilidades inventados, y deja de guardarse `last_evaluation`. Es un diálogo accesible (foco, Escape, `aria-modal`).
- Sin botón de pista antes de responder; errores de carga y envío visibles con el mensaje del servidor (nivel bloqueado, enfriamiento).
- Corrige un error del ciclo anterior: `PreguntasPage` aún declaraba `ProfileApi` en `providers` sin importarlo.

### Pruebas
- learning-paths: autoría restringida y cursos de práctica sin premios, claves barajadas y origen, certificación con criterio objetivo, enfriamiento, errores con código y respuestas ajenas.
- db: migración `0017` (clave conservada, letras variadas, origen marcado).
- Frontend: cuestionario sin pista, resultado honesto, nivel bloqueado y enfriamiento; Playwright `e2e/learning-paths-integrity.spec.ts`.

### Pendiente para revisión humana
- Informe de certificados emitidos desde cursos de autoría en el `RUNBOOK`, para decidir si se revocan.

## [Sin publicar] — learner-profile 3.0.0 (auditoría: ciclos 0–4)
> Entregado sin ejecutar: las pruebas nuevas quedan para correrse en Docker y CI. **Requiere aprobación humana** para aplicar la migración `0015_profile_status_outbox` en producción (borra los eventos `profile.*` del outbox).

### Decisiones aplicadas
- **Menores:** no hay flujo de autorización parental; menores de `MIN_AGE` (14) no pueden crear perfil y reciben un mensaje claro. Se retira el token parental y su secreto por defecto.
- **Edad:** obligatoria para verificar la edad mínima, pero solo se guarda el tramo (`age_band`).
- **Outbox y `update-from-ia`:** se retiran (sin consumidores). curriculum lee el perfil en el servidor.
- **Propósitos:** `educational_profiling` obligatorio para personalizar; `ai_external_processing` y `affective_coaching` opcionales.

### learner-profile
- Seguridad y datos: errores `ErrorResponse` con `detail.code`, `/docs` ocultos en producción, `APP_ENV` (acepta `ENV`), validación de `INTERNAL_API_KEYS`, `PII_ENCRYPTION_KEY` y `PII_PSEUDONYM_SALT` en producción, permisos por servicio (`require_service`) en rutas internas.
- Supresión: borra también los eventos de outbox con datos del usuario. Exportación con nombre y país descifrados, consentimientos y solicitudes.
- Perfil: `status` (`draft`/`diagnosed`), 3 escenarios fijos (LLM o respaldo), respuestas completas y una sola vez, reinicio explícito (`restart=true`), `GET /profile/me/diagnostic` para retomar, `PATCH /profile/me` (rectificación) y `GET /profile/me/summary`.
- Consentimientos: catálogo cerrado atado a la versión del aviso (hash del texto en la evidencia), sin duplicados, `GET /consents/status` y `GET /privacy/internal/consents/{user_ref}`; sin consentimiento de IA externa el diagnóstico usa solo modelos locales.
- Auditoría en `privacy_audit_logs`, límites por usuario (`init`, escrituras, `export`) y métricas en `/metrics`.

### kronlearn-shared 0.8.0
- `ProfileSummaryContract`, `ConsentPurpose`, `ConsentStatusContract`, `PROFILE_ENDPOINTS`, `profile_url`; `LearnerProfile` 1.1 con `status`.
- `kronlearn_shared.privacy.ConsentChecker` (caché de 60 s, fallo cerrado) y `privacy_mode` por llamada en el gateway LLM.

### Consumidores
- **curriculum:** diseño y recalibración con el perfil del servidor (el del cliente se ignora; 409 sin perfil o sin diagnóstico) y en modo local sin consentimiento de IA externa.
- **coaching:** sin `affective_coaching` no detecta ni guarda el estado emocional; sin `ai_external_processing` responde con modelos locales.
- **activities y challenges:** usan `GET /profile/me/summary` con `profile_url`.
- **Frontend:** modelos y `ProfileApi` sobre el contrato real; `ProfileStore` (regla única de perfil completo, sin `localStorage`); onboarding rehecho en el Design System (etiquetas, consentimientos, edad mínima, errores visibles, reinicio confirmado); diagnóstico como `radiogroup` con progreso, volver atrás y foco gestionado; Privacidad y Preferencias con interruptores por propósito e historial ARCO; el perfil se limpia al cerrar sesión.
- **docker-compose:** `APP_ENV`, `PII_ENCRYPTION_KEY`, `PII_PSEUDONYM_SALT` y datos del responsable en profile.

### Pruebas
- learner-profile: onboarding con consentimiento, edad mínima y validaciones, rectificación y resumen, catálogo y versiones de consentimientos, endpoint interno restringido, modo local de IA, límite de `init`, auditoría seudonimizada y métricas, cifrado y exportación, outbox tras la supresión y contrato del proveedor.
- shared: contratos de perfil, `ConsentChecker` y `privacy_mode`. curriculum: perfil del servidor y consentimiento. coaching: sin consentimiento afectivo. db: migración `0015`.
- Frontend: `ProfileStore`, `ProfileApi`, onboarding, diagnóstico, Privacidad y Preferencias; Playwright `e2e/profile-onboarding.spec.ts` con axe.

### Ciclo 5 — cierre de pendientes
- **Frontend:** se retira `perfil_segmento` de lista de cursos, niveles, workspace, dashboard y Mis certificaciones; `CursosApi.getCursos()` y `getPreguntas(nivelId)` ya no reciben segmento. Mis certificaciones deja de mostrar "Segmento: Alfa" y sigue encontrando certificados antiguos con el sufijo " - Alfa". Practicar un nivel retoma el onboarding si falta el perfil o el diagnóstico (`ProfileStore.pendingRoute`).
- **learning-paths:** `segmento` en `GET /certificaciones` queda marcado como obsoleto en OpenAPI (no filtra).
- **evaluation:** sin `ai_external_processing` la evaluación de entregas usa solo modelos locales (`ConsentChecker`, `PROFILE_URL`).
- **Pruebas:** `preguntas.page.spec.ts` y prueba de modo local en evaluation.

### Ciclo 6 — cierre de la etapa
- **Tablas huérfanas (migración `0016_drop_orphan_tables`, requiere aprobación humana):** se retiran `user_course_progress` (duplicaba `user_level_progress` de learning-paths) y `ai_traces` (nunca se escribió; las trazas del gateway viven en memoria y la observabilidad va por métricas y logs). El downgrade recrea ambas tablas vacías. `retention_manager.py` deja de purgar `ai_traces` (se quita `--traces-days`).
- **Sesión (auth):** el refresh token deja de viajar en el cuerpo de `login`, `refresh` y `password/change`; solo existe en la cookie `HttpOnly` `kl_refresh` (ruta configurable con `AUTH_COOKIE_PATH`, por defecto `/`; detrás de nginx se puede acotar a `/api/auth/`). `refresh` y `logout` lo leen únicamente de la cookie (el cuerpo se ignora); sin cookie → 401 `refresh_missing`, y un token revocado o expirado borra la cookie. Cada respuesta expira la cookie heredada `refresh_token` para que no compita con la nueva (por eso cambia el nombre).
- **Frontend:** `tokenStore` guarda solo el access token en memoria (sin `refreshToken`), `AuthApi.refresh()`/`logout()` no envían tokens, el login usa `withCredentials` y se eliminan los respaldos a `localStorage.getItem('token')` en coaching, cursos, actividades y entrenamiento; las claves heredadas se purgan.
- **Despliegue:** tras publicar auth, las sesiones abiertas con la cookie antigua deben iniciar sesión una vez.

## [Sin publicar] — Gamificación, Ciclo 5 (calidad continua y escalado)
> Entregado sin ejecutar: las pruebas nuevas y los jobs de CI quedan para verificarse en Docker y en el primer PR.

### CI (`.github/workflows/kronlearn-ci.yml`)
- `frontend-quality`: lint, typecheck, pruebas unitarias (Vitest) y build; `npm audit --omit=dev --audit-level=high` ya no lleva `|| true`.
- `frontend-e2e`: Playwright (gamificación, privacidad, smoke y la nueva suite de accesibilidad con axe) en cada PR a `develop` y `main`.
- `gamification-postgres`: la suite de gamification sobre PostgreSQL 16 (concurrencia, idempotencia y tope diario reales).
- `e2e-http-privacy`: las E2E HTTP del Ciclo 4 pasan a `tests/e2e_http/` y corren con 10 servicios reales sobre PostgreSQL.
- Corregidos los 4 avisos de ruff que hacían fallar `backend-and-db-tests` (`os` sin uso en certificates, import fuera de lugar en learning-paths y dos falsos positivos S107 en `jwt.py`).

### Frontend
- `vitest` fijado en `^3.2.4` (el rango que acepta `@angular/build` 20; con 5.x `npm ci` fallaba por peers); se retiran karma y jasmine, que no se usaban, y `tsconfig.spec.json` usa `vitest/globals`.
- `@playwright/test` y `@axe-core/playwright` declarados; scripts `test:ci`, `e2e`, `e2e:install`. `playwright.config.ts` apunta al stack Docker con `KRONLEARN_E2E_URL`.
- Los mocks de plataforma de las E2E pasan a `e2e/support/mock-platform.ts`; nueva `e2e/a11y.spec.ts`.

### Contratos (`kronlearn-shared` 0.7.0)
- `GAMIFICATION_ENDPOINTS` y `gamification_url`: registro único de las rutas de gamification. learning-paths, challenges, activities y learner-profile construyen sus URL desde ahí.
- `kronlearn_shared.contracts.testing.assert_matches_contract`; los consumidores validan sus payloads y gamification verifica (`tests/test_contracts_provider.py`) que expone cada ruta con los modelos compartidos y que sus respuestas no traen campos fuera del contrato.

### Métricas (`gamification-service` 1.4.0)
- `GET /metrics` (Prometheus, `kronlearn_shared.observability.metrics`, sin dependencias nuevas): movimientos por resultado (`applied`, `duplicate`, `daily_cap`, `error`), XP otorgados y descontados por `source` y emisor, latencia del ranking y uso de su caché. `METRICS_TOKEN` opcional; nginx bloquea `/metrics` desde fuera.

### Prueba de carga
- `backend/kronlearn-gamification-service/loadtest/`: siembra de 100.000 usuarios, generador de tokens y script k6 con umbral p95 < 150 ms para `/ranking` y `/ranking/me`.

### Otros
- certificates reutiliza `SlidingWindowRateLimiter` de shared en lugar de su copia.
- SPDX unificado en MIT (el Dockerfile de gamification declaraba una licencia propietaria, a diferencia de `LICENSE`).

### Pendiente
- Renombrar los módulos `base_*` de gamification (requiere borrar archivos en tu copia).
- Fijar versiones exactas en los `requirements.txt` y las 19 diferencias previas entre modelos y migraciones.
- E2E de Playwright contra el stack Docker completo en CI (hoy corre con mocks de contrato; contra Docker, en local con `KRONLEARN_E2E_URL`).

## [Sin publicar] — Gamificación, Ciclo 4 (privacidad, retención y antiabuso)
> **Requiere aprobación humana** antes de aplicar en producción la migración `0014_gamification_privacy_abuse` (y `0012`/`0013` si aún no se aplicaron).

### Decisiones aplicadas
- **Retención**: el ledger de más de 365 días se consolida por usuario en un movimiento `consolidated` (el saldo y las insignias se conservan); días de estudio, 365 días; rechazos por tope, 90 días.
- **Tope diario**: 2000 XP por servicio emisor y usuario por día UTC (`POINTS_DAILY_CAP_PER_ISSUER`, `0` lo desactiva). Los ajustes administrativos no tienen tope.
- **Límite por usuario** en endpoints del estudiante: 120 lecturas y 20 escrituras por minuto y réplica.
- **Ocultarse del leaderboard** excluye al usuario del ranking global y de la liga semanal. En la liga el cambio tarda hasta 60 s (caché); si gamification no responde se usa la última lista conocida y, sin lista previa, se muestra a todos con una advertencia.

### Base de datos
- `0014_gamification_privacy_abuse`: `user_points.hidden_from_leaderboard` (`false` por defecto) y tabla `points_award_rejections`. El esquema pasa a 44 tablas.
- `retention_manager.py`: `consolidate_points_ledger` y plazos para `user_study_days` y `points_award_rejections` (`--points-ledger-days`, `--study-days-days`, `--award-rejections-days`).

### `kronlearn-shared` 0.5.0 (retrocompatible)
- `SlidingWindowRateLimiter` pasa a `security.rate_limit` (challenges lo reutiliza en vez de duplicarlo).
- `InternalServiceClient.delete_json` (acepta `204`); los reintentos respetan `Retry-After` y no reintentan esperas de más de 30 s.
- Contratos `GamificationPreferencesContract`, `GamificationExportContract`, `GamificationErasureResultContract`, `HiddenLeaderboardHandlesContract` y `LeaderboardEntryContract.hidden`.

### `gamification-service` 1.3.0
- `GET`/`PUT /preferences/me`; `ranking/me` informa `hidden`.
- `internal/users/{user_ref}/export`, `DELETE internal/users/{user_ref}` e `internal/leaderboard/hidden-handles` (`X-API-KEY`).
- `add-internal` responde `429` con `Retry-After` al superar el tope y registra el intento.

### Consumidores
- **learner-profile**: la exportación ARCO reúne gamification, curriculum y evaluation (`unavailable_services` si alguno falla) y `DELETE /privacy/me` suprime en cascada en gamification, curriculum, evaluation, challenges y certificates. Los fallidos quedan pendientes en el outbox y `POST /privacy/internal/erasure/retry` los reintenta. Antes la supresión solo borraba el perfil local.
- **challenges**: la liga semanal excluye a los usuarios ocultos; la ruta pasa a `async`.
- **Frontend**: interruptor "Mostrar mi alias en el leaderboard" en Privacidad y Preferencias; aviso en el leaderboard cuando estás oculto; la exportación avisa qué servicios no respondieron; etiqueta "Saldo consolidado".
- **nginx** bloquea `gamification/.../internal/`, `gamification/.../streak/events` y `profile/.../privacy/internal/`.
- **docker-compose**: variables del tope y de los límites en gamification; URLs de la cascada ARCO en profile.

### Pruebas
- Backend: 12 suites en verde (gamification 80 en SQLite y 85 en PostgreSQL, incluida la concurrencia del tope: 50 × 100 XP → 20 aplicados, 30 rechazados).
- Migración `0014` en PostgreSQL: upgrade, downgrade y upgrade sin pérdida de datos; consolidación del ledger verificada en PostgreSQL (saldo intacto, idempotente).
- E2E HTTP con gamification, learner-profile, challenges, curriculum, evaluation y certificates reales sobre PostgreSQL: 31/31.
- Frontend: 71 pruebas unitarias; Playwright 25/25 (incluye el flujo de ocultarse y axe en tema claro y oscuro).

### Cierre de brechas (misma entrega)
- **`kronlearn-shared` 0.6.0**: `kronlearn_shared.privacy.create_internal_privacy_router`, router interno de exportación y supresión ARCO (solo `INTERNAL_API_KEYS`, supresión en una transacción e idempotente, auditoría sin `user_ref`). Lo usan los cuatro servicios siguientes, que solo aportan sus funciones de exportar y borrar.
- **coaching**: exporta y suprime contexto (con estado emocional), conversación e interacciones. Agrega `INTERNAL_API_KEYS` (también en `docker-compose`) y lee la clave JWT en cada petición.
- **activities**: progreso por actividad y repasos de flashcards; actividades y glosario compartidos se conservan.
- **learning-paths**: cursos personalizados (con niveles y preguntas), progreso por nivel y cursos completados; los cursos de catálogo no se borran.
- **notifications**: avisos del usuario; los tokens `IA_*` heredados no dan acceso a estas rutas.
- **learner-profile**: la cascada pasa de 5 a 9 servicios (`COACHING_URL`, `ACTIVITIES_URL`, `LEARNING_PATHS_URL`, `NOTIFICATIONS_URL`).
- **nginx** bloquea `/internal/` de coaching, activities, levels y notifications.
- **Migración `0011`**: rama sin conexión para `export-sql` (la ruta con conexión no cambia). `db/sql/schema_up.sql` y `schema_down.sql` regenerados hasta `0014`.
- Pruebas: 12 suites en verde (shared 45, db 7 con la regresión de `export-sql`); E2E HTTP con los 10 servicios reales sobre PostgreSQL 15/15 (ninguna fila del usuario en 24 tablas con `user_ref`, datos de otro usuario y contenido compartido intactos) y la E2E anterior 31/31; el SQL exportado produce el mismo esquema que Alembic.

### Pendiente conocido
- `ai_traces` y `user_course_progress` tienen `user_ref` pero ningún servicio las escribe ni las borra (`ai_traces` se purga por antigüedad).

## [Sin publicar] — Gamificación, Ciclo 3 (experiencia en el frontend)
### Decisiones aplicadas
- La unidad visible es **XP** en todas las vistas (topbar, dashboard, notificaciones, Mi progreso, leaderboard). Los "Puntos" de la liga semanal pasan a llamarse **puntaje de liga**, porque son una suma de porcentajes de acierto y no XP.
- Se conserva el ranking global y se suma la liga semanal como segunda pestaña del leaderboard.

### Frontend
- **Mi progreso** (`/gamification/points`) reemplaza la tarjeta "Mis Puntos": saldo, rango con barra hacia el siguiente, racha con los últimos 7 días en la zona horaria del usuario, insignias e historial paginado. Cada sección tiene sus estados de carga, vacío y error con "Reintentar"; un error ya no se muestra como 0.
- **Leaderboard** (`/gamification/ranking`): tabla semántica con `caption`, top 10 más una fila "Tu posición" si estás fuera de él, pestañas Global y Liga semanal (patrón WAI-ARIA, operables con flechas, Inicio y Fin) y medallas con texto accesible.
- Aviso **"+N XP · motivo"** tras aprobar un nivel o cerrar un duelo, y "¡Nuevo rango!" al subir. El monto y el motivo salen del historial del ledger, no de restar saldos.
- `ProgressStore` es la fuente única del saldo. El topbar se actualiza sin recargar, muestra "— XP" si gamificación falla y el indicador enlaza a Mi progreso. Se agregó la entrada "Progreso" en la navegación y en el menú móvil.
- **Topbar sin destinos fuera de pantalla** (defecto previo): con etiquetas la navegación mide unos 1.780 px y ya dejaba "Inicio" y "Cursos" fuera a 1280 px. Ahora muestra etiquetas desde 1840 px, solo iconos entre 1025 y 1839 px (con etiqueta accesible y tooltip) y menú hamburguesa hasta 1024 px; la barra inferior de tablet, que tampoco cabía, se reemplazó por ese menú. Colores fijos reemplazados por tokens; el botón "Salir" pasa a contraste AA (antes 3,76:1).
- Avisos globales: las regiones `aria-live` existen desde el inicio, para que los lectores de pantalla las anuncien, y un aviso nuevo ya no se oculta antes de tiempo por el temporizador del anterior.
- Bandeja de notificaciones con etiquetas en español por tipo; antes mostraba el identificador, por ejemplo "Badge awarded".
- Control flow `@if`/`@for`, `OnPush`, `rxResource`, solo tokens semánticos del Design System y componentes `kl-*`; se eliminaron las clases de utilidades inexistentes.

### Backend
- `gamification-service`: `GET /ranking` paginado (`offset`) con ranking de competición (`RANK()`: los empates comparten posición). Se agregan `GET /ranking/me` y una caché de 30 s por réplica (`RANKING_CACHE_SECONDS`) que se invalida con cada movimiento.
- `challenges-service`: la liga semanal marca `is_me`, los empates comparten posición y el orden es estable (antes, a igual puntaje, las posiciones eran distintas y arbitrarias).
- `kronlearn-shared` 0.4.0: `WeeklyLeagueEntryContract.is_me` (aditivo).

### Pruebas
- Frontend: 66 pruebas unitarias (18 nuevas) y `e2e/gamification.spec.ts` (Playwright, con servicios simulados según los contratos). La spec cubre los recorridos del roadmap: nivel aprobado → "+N XP" → topbar → Mi progreso; "Tu posición" fuera del top; error con reintento; leaderboard con teclado.
- Verificado con axe-core (sin violaciones serias ni críticas en Mi progreso, leaderboard global y liga semanal, en tema claro y oscuro) y sin desborde horizontal a 360, 768 y 1280 px.
- `certificate-wallet`: iconos agrupados en un objeto. Con campos sueltos (`AwardIcon = Award`), el bundler de pruebas los dejaba `undefined` cuando otra spec también usaba Lucide.

## [Sin publicar] — Gamificación, Ciclo 2 (rachas persistentes, rangos e insignias)
### Base de datos
- **Migración `0013_gamification_progress`** (reversible): `user_streaks`, `user_study_days` y `user_badges`. El backfill otorga las insignias de rango que ya corresponden a cada saldo. Las rachas parten en cero: antes vivían en memoria del proceso. Verificada en SQLite y PostgreSQL 16 (upgrade con datos, rollback a `0012` sin tocar puntos y reinstalación). El esquema pasa a 43 tablas. **Aplicarla en producción requiere aprobación humana.**

### `kronlearn-shared` 0.3.0 (retrocompatible)
- Nuevos contratos: `PointsBalanceContract`, `TierContract`, `BadgesContract`, `BadgeContract`, `StudyEventContract`, `StudyEventResultContract` y `STUDY_SOURCES`.

### `gamification-service` 1.2.0
- **Rachas persistentes derivadas de actividad real**: solo cuentan eventos de estudio de otros servicios (`level_passed`, `course_completed`, `duel_result`, `activity_completed`), contados por día en la zona horaria del usuario y respetando el horario de verano. Los protectores se aplican solos: se gana uno cada 7 días, con un máximo de 2. Un reinicio ya no borra rachas.
- **Cambio de comportamiento**: `POST /streak/checkin` queda obsoleto y ya no suma días; los minutos y el protector que declara el cliente se ignoran. `StreakStatusOut` deja `minutes_today` y `daily_goal_minutes` y agrega `timezone`, `last_study_date`, `studied_today` y `at_risk`. No hay consumidores en el frontend.
- Endpoints nuevos: `PUT /streak/settings`, `POST /streak/events` (interno) y `GET /badges/me`. `GET /points/me` devuelve `PointsBalanceContract` (agrega rango y avance; conserva `user_ref` y `total_points`).
- Gamificación es la única fuente de rangos e insignias. Las insignias se guardan en la misma transacción del movimiento, una vez por usuario, con la transacción que las originó.
- Notificaciones `badge_awarded` y `streak_lost` a `notifications-service`, enviadas después del commit: un fallo nunca revierte puntos.
- Corregido antes de publicar: con psycopg 3, `rowcount` vale -1 en `INSERT … ON CONFLICT`. Las inserciones idempotentes usan `RETURNING`; sin esto, en PostgreSQL no se habría contado ningún día ni insignia nueva.

### Consumidores
- `activities-service`: se eliminan `MASTERY_TIERS` y `POINTS_PER_TIER`. `progress-summary` y `achievements` leen rango e insignias de gamificación, con la misma forma de respuesta; si gamificación falla, el rango es "No disponible" en lugar de uno inventado. Completar una actividad por primera vez envía un evento de estudio.
- **Corrección de umbrales de logros**: el logro de nivel L se desbloqueaba recién con L×5000 puntos, desfasado un nivel respecto del rango mostrado ("Maestro" pedía 25.000 puntos aunque el rango empieza en 20.000). Ahora cada insignia se obtiene al alcanzar su rango.
- `notifications-service`: acepta los tipos `badge_awarded` y `streak_lost`.
- Frontend: `NotificationType` sincronizado con el backend; le faltaban `challenge_sent`, `course_designed`, `evaluation_ready` y `route_adapted`.

### Configuración
- `STREAK_DEFAULT_TIMEZONE` en `.env.example` y en el compose (por defecto `UTC`). La imagen de gamificación incluye `tzdata`.

## [Sin publicar] — Gamificación, Ciclo 1 (ledger, contratos e integración confiable)
### Base de datos
- **Migración `0012_points_ledger`** (reversible): tabla `points_transactions` con idempotencia única por `(issuer_service, user_ref, idempotency_key)`, `CHECK balance_after >= 0` e índice `ix_user_points_ranking`. El backfill crea un movimiento de apertura por saldo existente. Verificada en SQLite y PostgreSQL 16 (upgrade con datos, rollback a base y reinstalación). **Aplicarla en producción requiere aprobación humana.**

### `kronlearn-shared` 0.2.0 (retrocompatible)
- `contracts/gamification.py`: `PointsAwardContract`, `PointsAwardResultContract`, `PointsHistoryContract`, `LeaderboardEntryContract`.
- `APIKeyValidator.verify_service` y `resolve_internal_api_key`: identidad opcional del emisor con entradas `servicio:secreto` en `INTERNAL_API_KEYS`; las entradas sin prefijo siguen siendo válidas.
- `install_error_handlers`: errores con el contrato `ErrorResponse` (`error_code` estable, `trace_id`) conservando `detail`.
- `InternalServiceClient.post_json(retries=…)`: reintentos con backoff solo para errores transitorios (desactivado por defecto).

### `gamification-service` 1.1.0
- Cada movimiento de puntos es una transacción atómica: bloqueo de fila (`FOR UPDATE`), saldo y movimiento en el ledger. La idempotencia en memoria se reemplaza por idempotencia persistente; probado con 50 hilos concurrentes en PostgreSQL.
- `add-internal` y `add` responden `PointsAwardResultContract` (`requested_delta`, `applied_delta`, `duplicate`, `transaction_id`; `delta_points` queda como alias obsoleto de `applied_delta`).
- **Cambio de contrato** en `POST /points/add` (solo administradores): `target_user_ref` y `reason` obligatorios, límite `ADMIN_ADJUSTMENT_LIMIT` (5000) y `actor_ref` auditado.
- Nuevo `GET /points/me/history` paginado.
- Capa de servicios, engine perezoso con `URL.create` y `pool_pre_ping`, errores estándar, OpenAPI deshabilitado en producción, healthcheck de Docker sobre `/ready` e imagen sin `gcc`/`libpq-dev`/`requests`.

### Consumidores
- `learning-paths-service`: otorga puntos con `PointsAwardContract`, claves idempotentes `level-pass:{level_id}` y `course-complete:{course_id}`, cliente compartido con reintentos y registro de cada fallo.
- `challenges-service`: usa el contrato compartido (`source=duel_result`) y reintentos seguros.
- Frontend: `AdminPointsAdjustmentDto` incluye `reason`.

### Documentación
- `DATA_SCHEMA.md` y `RUNBOOK.md`: el esquema tiene 40 tablas (antes decían 33).

## [Sin publicar] — Gamificación, Ciclo 0 (contención)
### Corregido
- **Topbar y zona autenticada**: `GamificationApi` y `NotificationsApi` ahora son `@Injectable({ providedIn: 'root' })`. Antes el topbar lanzaba `NG0201` al no tener proveedor en su árbol de inyección.
- **Ranking para estudiantes**: el frontend consume `GET /gamification/ranking` (antes `/ranking/admin`, que devolvía `403` y redirigía a `/forbidden`) y mapea el contrato real del backend.
- **Idempotencia de `add-internal`**: la clave se registra solo tras una escritura exitosa; un fallo de base de datos ya no hace que el reintento pierda los puntos.

### Seguridad y privacidad
- **Ranking seudonimizado**: `/gamification/ranking` devuelve `handle` (`pseudonymize_ref`, misma sal que la liga semanal) e `is_me`, nunca `user_ref`; `/ranking/admin` conserva `user_ref` para administradores. Desempate determinista.
- **Arranque seguro**: con `APP_ENV=prod`, `gamification-service` no arranca sin `INTERNAL_API_KEYS` ni `PII_PSEUDONYM_SALT`; en desarrollo registra una advertencia.
- **Mínimo privilegio**: `docker-compose` deja de inyectar `CERT_SIGNING_SECRET` y `APP_BASE_URL` en `gamification`.

### Calidad
- Suite de `gamification-service` separada por comportamiento (28 pruebas, antes 1) con regresiones de idempotencia, ranking y configuración.
- Prueba unitaria de `GamificationApi` en el frontend (inyección raíz y contratos).

## [1.2.0] — Hardening Integral, UX/UI WCAG AA y Evolución E-Learning (Ciclos 0–5)
### Seguridad y Estabilidad
- **Hardening de Backend**: Protección contra manipulación de rúbricas/umbrales y prompt injection (`evaluation-service`), bloqueo de IDOR/auto-emisión/revocación en `certificates-service`, deduplicación de `question_id` y verificación de niveles bloqueados en `learning-paths-service`, actualización atómica de XP con idempotencia en `gamification-service`, validación de contraseñas y revocación de `OutstandingToken` en `auth-service`, verificación HMAC de consentimiento parental y cifrado `FieldEncryptor` en `learner-profile-service`.
- **Estandarización y Observabilidad**: `LLMGateway` con `deque` acotado, `x-goog-api-key` en header y HKDF en `kronlearn-shared`; CORS estricto, JSON logging y `/ready` con `db_check_fn` en todos los servicios.
- **Sesión y Flujos E2E**: Restauración de sesión vía cookies `HttpOnly` en `AuthGuard`/`errorInterceptor`, `EvaluatePage` conectada a rúbrica real, `AiCourseGeneratorComponent` directo para usuarios existentes y `GlobalErrorHandler` + endurecimiento CSP/CORS en Nginx.

### UX/UI y Nuevas Funcionalidades
- **Interfaz y Accesibilidad**: `TopbarComponent` unificado con iconos Lucide y conteo de no leídas, `DashboardPage` con métricas reales sin exposición de topología interna, confirmación en borrado de cuenta, y selección por clic/teclado en actividades.
- **Ecosistema E-Learning Avanzado**: Landing pública (`/`), notas Markdown persistentes por nivel con exportación `.md`, módulo de Repaso Espaciado SM-2 (`/entrenamiento/flashcards`), rachas diarias con *streak freeze*, portafolio público SSR (`/u/:handle`), Sandbox interactivo en Workspace, duelos 1v1 con ligas semanales anonimizadas, Estudio de Creación Asistida en `/admin` y analítica de competencias / peer review.
- **Despliegue 1-Comando**: `docker compose --env-file .env -f deploy/docker-compose.yml up --build -d` con aprovisionamiento automático de `admin_kron` (`ensure_superuser`).

## [1.1.0] — Estandarización KronForge, BD Independiente y Privacidad
### Arquitectura de Datos e IA
- **Base de datos independiente (`db/`)**: Esquema unificado consolidado con **33 tablas** y 6 migraciones Alembic reversibles (`0001` a `0006`), CLI `db_manager.py` (`install`, `rollback`, `status`, `export-sql`), SQL completo (`db/sql/schema_up.sql`, `schema_down.sql`) y job de retención `retention_manager.py`.
- **Gateway LLM Agnóstico (`kronlearn-shared`)**: Implementado `LLMGateway` vía `httpx` para **Groq**, **Ollama** local open-weight, **Gemini**, **OpenAI-compatible** y `DeterministicFallbackProvider`, con reintentos, fallback automático y validación Pydantic v2.

### Privacidad, Cumplimiento y Open Source (MIT)
- **Licenciamiento Open Source**: Licencia **MIT** (`@Blandskron`), encabezados SPDX MIT y estandarización **KronForge v3.5.0** (`Score 100/100`, CI/CD en `.github/workflows/kronlearn-ci.yml`).
- **Controles de Privacidad**: `consent_records` (ISO/IEC TS 27560:2023), endpoints `/api/v1/privacy/*`, portabilidad y supresión ARCO/ARCOP (`dsar_requests`, `/auth/me/export/`, `DELETE /auth/me/`), `PIIRedactor` y modo `strict-local` en `LLMGateway`, *age-gate* para menores, transparencia IA (EU AI Act Art. 50) + revisión humana (GDPR Art. 22), `FieldEncryptor` / `pseudonymize_ref`, `privacy_audit_logs` y eliminación de JWT/PII en `localStorage`.

## [1.0.0] — Lanzamiento Inicial de KronLearn
### Características Principales
- **Ecosistema Modular**: 11 microservicios backend (`backend/`), paquete compartido (`backend/kronlearn-shared`), aplicación web Angular 20 (`frontend/kronlearn-app`), gobernanza de datos con Alembic (`db/`) y orquestación de despliegue (`deploy/docker-compose.yml`).
- **Aprendizaje Universal Adaptativo**: Perfilamiento cognitivo agnóstico a la temática, diseño curricular dinámico con rúbricas, evaluación continua por criterios, acompañamiento emocional con filtro ético y certificación digital PDF/HTML.
- **Seguridad y Observabilidad**: Autenticación JWT asimétrica RS256, validación `X-API-KEY` en tiempo constante (`hmac.compare_digest`), CORS estricto, endpoints `/health` y `/ready`, logging JSON y trazabilidad `X-Trace-ID`.
