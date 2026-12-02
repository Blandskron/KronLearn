# KronLearn — Auditoría Integral, Análisis UX/UI y Roadmap de Evolución

> **Fecha de auditoría:** 2026-12-02  
> **Alcance:** 11 microservicios backend (`backend/kronlearn-*-service`), librería compartida (`backend/kronlearn-shared`), capa de datos (`db/`) y aplicación web (`frontend/kronlearn-app`).  
> **Baseline verificada en repositorio:**
> - `db/tests`: **3/3 passed** (`pytest`)
> - `backend/kronlearn-shared/tests`: **19/19 passed** (`pytest`)
> - `backend/kronlearn-auth-service`: **3/3 passed** (`manage.py test accounts`)
> - `backend/kronlearn-learner-profile-service`: **1/1 passed** (`pytest`)
> - `backend/kronlearn-notifications-service`: **1/1 passed** (`pytest`)
> - `frontend/kronlearn-app`: **`ng build` exitoso** (con advertencia de ejecución de limpieza de sesión durante prerender SSR)
> - `ruff check backend db`: **1 error** (`B011` assert-false)

---

## 1. Resumen Ejecutivo

KronLearn posee una base arquitectónica sólida (monorepo con bounded contexts claros, contratos Pydantic v2 en `kronlearn-shared`, gobernanza centralizada de esquema en `db/` con Alembic, `LLMGateway` con fallback determinista y Design System emergente en Angular 20).

Sin embargo, la auditoría 1 a 1 reveló **brechas críticas** que impiden llevar la plataforma a producción o brindar una experiencia de aprendizaje fluida:

1. **Seguridad y Control de Acceso (Backend):** Existen vulnerabilidades críticas de IDOR y escalamiento de privilegios (auto-emisión y revocación de certificados sin rol, manipulación de rúbricas y umbrales desde el cliente en evaluaciones, inflación de puntaje por `question_id` duplicado, bypass de consentimiento parental en menores de 14 años y race conditions en asignación de XP).
2. **Flujos Rotos o Mockeados (Frontend + Integración):** La sesión del usuario se pierde al recargar la página (`F5`), el generador universal de cursos entra en bucle de redirección para usuarios con perfil, la consola de administración falla al cargar (`NullInjectorError`), la evaluación por rúbrica ignora al backend y devuelve siempre mocks, y el Dashboard muestra métricas e insights estáticos junto con topología interna de agentes.
3. **Transparencia de IA (Regla Global `AGENTS.md`):** Múltiples vistas del frontend (`login`, `dashboard`, `coaching`, `evaluation`, `curriculum`, `finalize`) y respuestas del backend (`target_agent="curriculum_engine"`, `"Soy COACHING"`) exponen la cantidad, nombres y topología interna de agentes.
4. **Experiencia de Usuario (UX/UI):** Conviven dos lenguajes visuales (componentes modernos `kl-*` con Lucide vs. topbar/páginas legacy con emojis e inline styles), faltan estados de error y confirmación en acciones destructivas (borrado de cuenta sin modal de confirmación), y existen barreras de accesibilidad (WCAG).

---

## 2. Auditoría Detallada de Backend (1 a 1)

### 2.1 `kronlearn-shared` (Librería Compartida)
- **Estado de pruebas:** 19/19 tests pasando.
- **Hallazgos:**
  - **[Medio] Fuga de PII en fallback de `LLMGateway`** (`kronlearn_shared/ai/gateway.py:67-76, 129-138`): `generate_text` y `generate_structured` calculan `safe_user_ref`, pero al caer en `deterministic-fallback` registran `AITraceEntry` con el `user_ref` crudo.
  - **[Medio] Salt por defecto y cifrado desactivado silenciosamente** (`kronlearn_shared/security/encryption.py:16-29, 47`): Usa `"kronlearn-default-salt"` si falta `PII_PSEUDONYM_SALT`, desactiva `FieldEncryptor` devolviendo texto plano si falta `PII_ENCRYPTION_KEY`, y deriva la clave con SHA-256 simple en lugar de HKDF/PBKDF2.
  - **[Medio] API Key de Gemini en query string** (`kronlearn_shared/ai/providers.py:83-86`): Envía `?key=...` en la URL (riesgo de exposición en logs/proxies) en vez de usar el header `x-goog-api-key`.
  - **[Medio] Errores de parsing JSON no capturados en proveedores LLM** (`kronlearn_shared/ai/providers.py:70-73, 106-108`): `resp.json()` y el indexado de `choices`/`candidates` no capturan `(ValueError, KeyError, IndexError)`, provocando excepciones no controladas que saltan el mecanismo de retry/fallback.
  - **[Medio] Acumulación ilimitada de trazas en memoria** (`kronlearn_shared/ai/gateway.py:27`, `kronlearn_shared/orchestration/engine.py:72`): `self.traces` crece indefinidamente si la instancia se reutiliza entre requests.
  - **[Medio] Exposición de excepciones crudas en `/ready`** (`kronlearn_shared/observability/health.py:28-32`): Devuelve `str(exc)` en un endpoint público.
  - **[Medio] Bugs de indexado en `AgentOrchestrator`** (`kronlearn_shared/orchestration/engine.py:133, 163`): Hardcodea `blueprint.modules[0]` y toma `signal.adaptations[0].reason` aunque `action == "none"`.
  - **[Bajo/Medio] `create_jwt_dependency` no reenvía `audience`/`issuer`** (`kronlearn_shared/security/jwt.py:74-91`) y difiere el error de clave faltante hasta el primer request.
  - **[Bajo] Instanciación de `httpx.AsyncClient` por request** (`kronlearn_shared/ai/providers.py:60, 96`).

---

### 2.2 `kronlearn-auth-service` (Puerto 8000 — Django / DRF)
- **Estado de pruebas:** 3/3 tests pasando (cobertura mínima).
- **Hallazgos:**
  - **[Alto] Bypass de validadores de contraseña en registro** (`accounts/serializers/register_serializer.py:26-47`): `ModelSerializer` no invoca `validate_password()` configurado en `settings.py:185-192`; permite contraseñas triviales (ej. `"1"`) y `email` es opcional sin validación de unicidad.
  - **[Alto] `SECRET_KEY` y `POSTGRES_PASSWORD` inseguros por defecto** (`authproject/settings.py:32, 178`): Fallback a `"django-insecure-fallback-key-for-development-only"` y `"changeme"` incluso con `DEBUG=False`.
  - **[Alto] Borrado de cuenta incompleto en `DELETE /auth/me/`** (`accounts/views/me_view.py:43-52`): Anonimiza el usuario pero no revoca (`blacklist`) sus `OutstandingToken`, no limpia cookies de sesión y no notifica el borrado a servicios downstream (`learner-profile`, `notifications`).
  - **[Medio] Sin Rate Limiting / Throttling** (`authproject/settings.py:69-74`): `/auth/login/`, `/auth/register/` y `/auth/refresh/` expuestos a fuerza bruta.
  - **[Medio] Bugs de cookies en `LogoutView` y `RefreshView`** (`accounts/views/logout_view.py:44-59`, `accounts/views/refresh_view.py:12-17`): `LogoutView` no borra las cookies `access_token`/`refresh_token`; `RefreshView` ignora la cookie `HttpOnly` `refresh_token` y no actualiza cookies al rotar.
  - **[Medio] CORS/CSRF con `localhost` incondicional y claves RSA vacías silenciosas** (`authproject/settings.py:88-92, 122-123`).
  - **[Medio] Llamada HTTP síncrona bloqueante en registro y `print()`** (`accounts/views/register_view.py:57-85`): Bloquea hasta 3s llamando a `notifications-service` y duplica asignación al grupo `"user"`.
  - **[Bajo] Falta `/ready` con check de DB y código muerto** (`IsAdminGroup` sin uso).

---

### 2.3 `kronlearn-learner-profile-service` (Puerto 8001 — FastAPI)
- **Estado de pruebas:** 1/1 test pasando.
- **Hallazgos:**
  - **[Alto] Bypass trivial del consentimiento parental** (`app/services/profile_service.py:120-124`): Para menores de 14 años solo verifica que `parental_consent_token` sea un string no vacío (`"x"` pasa la validación), incumpliendo GDPR Art. 8 / Ley 21.719.
  - **[Medio] Error 500 por `ValidationError` en `emotional_state`** (`app/schemas/profile.py:81`, `app/services/profile_service.py:249-250`): `UpdateFromIARequest.emotional_state` acepta `str | None` pero `EmotionalBaseline.state` exige `Literal[...]`.
  - **[Medio] Doble commit no atómico en `init_profile`** (`app/repositories/profile_repo.py:75`, `app/services/profile_service.py:145-161`): Si falla el segundo commit, `profile_payload` queda con `profile_id` desincronizado.
  - **[Medio] PII sin cifrar en DB y falta de verificación de consentimiento** (`app/models/profile.py:25-27`, `app/services/profile_service.py:119`): `full_name`, `country` y `age` se guardan en texto plano pese a existir `FieldEncryptor`.
  - **[Medio] Binding de API key en import time y Outbox sin ACK/paginación** (`app/api/v1/profile.py:49, 54-69`, `app/core/security.py:11-14`): `GET /outbox/pending` no tiene paginación ni endpoint para marcar eventos como `processed`/`failed`.
  - **[Bajo/Medio] Revocación parcial de consentimientos** (`app/api/v1/privacy.py:20-23, 71-102, 130-149`): Acepta cualquier `purpose`, permite múltiples filas `"granted"` activas y `revoke_consent` solo revoca la más reciente (`.first()`).
  - **[Bajo] `generate_structured` omite `user_ref` en trazas** (`app/services/profile_service.py:110-115`).

---

### 2.4 `kronlearn-notifications-service` (Puerto 8005 — FastAPI)
- **Estado de pruebas:** 1/1 test pasando.
- **Hallazgos:**
  - **[Alto] CORS inseguro con wildcard + credenciales** (`app/core/cors.py:16-27`): En modo no-prod usa `allow_origins=["*"]` con `allow_credentials=True`, violando `kronlearn-shared/AGENTS.md`.
  - **[Alto] Pools de conexión SQLAlchemy duplicados** (`app/core/database.py:10-11`, `app/utils/common.py:5-7`): Crea dos engines independientes en el mismo proceso.
  - **[Medio] Validación JWT custom con fuga de errores** (`app/core/security/auth.py:43-76`): Reimplementa JWT en vez de usar `kronlearn-shared`, expone `f"Invalid token: {e}"` e ignora `uid`/`groups`/`roles`.
  - **[Medio] Código HTTP 200 en recurso inexistente o ajeno** (`app/api/v1/notifications.py:110-112`): `PATCH /{id}/read` devuelve `200 OK` con `{"success": False}` en lugar de `404 Not Found`.
  - **[Medio] Código muerto acoplado a dominio (viola `AGENTS.md`)** (`app/models/animal.py:1-30`, `app/services/notification_service.py:77-81`): Persisten `AnimalArchetype`, `UserAnimalHistory` y `random_animal()` (que además declara retorno `AnimalArchetypeOut` y retorna `None`).
  - **[Bajo/Medio] `os.getenv` en definición de clase y password sin `quote_plus` en `DATABASE_URL`** (`app/core/config.py:28, 52, 64-68`).
  - **[Bajo] Falta `/ready`, logging JSON, `CorrelationIdMiddleware`, y `GET /me/latest` ejecuta `DELETE` en DB** (`app/api/v1/notifications.py:70-77`).

---

### 2.5 `kronlearn-curriculum-service` (Puerto 8007 — FastAPI)
- **Estado de endpoints:** Todos conectados a DB (`CourseBlueprintRecord`, `CurriculumReviewRecord`, `QuickTrainingRecord`) y `LLMGateway`.
- **Hallazgos:**
  - **[Alto] IDOR y abuso de trigger privilegiado en `PATCH /api/v1/curriculum/levels/{level_id}/approve`** (`app/api/v1/curriculum.py:59-66`, `app/services/curriculum_service.py:230-251`): Ignora `_user` del JWT y confía en `payload.user_ref` del body para aprobar niveles ajenos y disparar `POST {LEVELS_URL}/api/v1/levels/{req.user_ref}/generate-next` usando `IA_CURRICULUM_TOKEN`.
  - **[Medio] Creación global de ejercicios sin rol en `POST /api/v1/training/`** (`app/api/v1/training.py:37-43`): Cualquier alumno puede insertar ejercicios globales activos para todos.
  - **[Medio] Exposición de respuesta correcta en `QuickTrainingOut`** (`app/schemas/curriculum.py:44-57`): `GET /training/` y `/training/random` devuelven `correct_option` al cliente antes de responder.
  - **[Medio] Mutación de título no persistida en `recalibrate_course`** (`app/services/curriculum_service.py:212-227`): Cambia `blueprint.title` solo en memoria tras el commit; `GET /courses/me` devuelve el título antiguo. Además usa `if/elif` excluyendo `accelerate` si hay `remedial_content`.
  - **[Medio] Posible `IndexError` en `_deterministic_blueprint`** (`app/services/curriculum_service.py:95, 151, 159`) si `profile.learning_goals` está vacío.
  - **[Bajo] Falta `max_length` en schemas, falta paginación en `GET /courses/me` y falta log de errores HTTP hacia `LEVELS_URL`**.

---

### 2.6 `kronlearn-learning-paths-service` (Puerto 8003 — FastAPI)
- **Estado de endpoints:** Conectados a DB (`Course`, `CourseLevel`, `LevelQuestion`, `UserLevelProgress`, `UserCourseCompletion`), excepto `POST /levels/{user_ref}/generate-next` que está **STUBBED** (retorna `202` sin acción).
- **Hallazgos:**
  - **[Crítico] Inflación de puntaje por `question_id` duplicado en `evaluate_level`** (`app/services/levels_service.py:157-164`): Iterar `payload.answers` sin deduplicar permite enviar el mismo `question_id` correcto `N` veces para obtener `100%` y aprobar el nivel.
  - **[Alto] IDOR y bypass de niveles bloqueados** (`app/api/v1/levels.py:49-58`, `app/services/levels_service.py:148-156`): `GET /{level_id}/questions` y `POST /evaluate` no validan `level.course.user_ref == user.user_ref` ni si el nivel está desbloqueado (`locked`).
  - **[Alto] Farmeo infinito de puntos al re-evaluar** (`app/services/levels_service.py:182-183`): `_award_points` se ejecuta cada vez que se aprueba el nivel sin verificar si ya estaba aprobado (`was_already_passed`).
  - **[Alto] `materialize_blueprint` genera niveles imposibles de evaluar y puede crashear con 500** (`app/services/levels_service.py:41-65, 154-155`): Crea niveles con `questions=[]`, pero `evaluate_level` exige preguntas (`400`); si el blueprint no tiene niveles, `CourseCreateIn` falla con `ValidationError` (500).
  - **[Medio] `upsert_level_progress` sobrescribe un puntaje mayor con uno menor** en reintentos (`app/repositories/levels_repo.py:82-86`).
  - **[Medio] Endpoint stubbed `POST /levels/{user_ref}/generate-next`** (`app/api/v1/levels.py:70-75`).
  - **[Bajo] Falta paginación en `GET /levels/me` y variable `NOTIFICATIONS_URL` sin uso**.

---

### 2.7 `kronlearn-activities-service` (Puerto 8004 — FastAPI)
- **Estado de endpoints:** CRUD conectado a DB (`Activity`, `UserActivityProgress`, `GlossaryTerm`) + agregadores HTTP hacia Profile, Gamification, Levels y Certificates.
- **Hallazgos:**
  - **[Alto] `get_progress_summary` siempre calcula `modules_completed = 0`** (`app/services/activity_service.py:61-66`): Espera una lista plana de niveles con `"status": "completed"`, pero `GET /api/v1/levels/me` retorna `list[CourseTreeOut]` (anidado por curso). El bug estaba oculto por un mock desalineado en el test.
  - **[Medio] Creación global de actividades y glosario sin verificación de rol** (`app/api/v1/activities.py:37-52`, `app/api/v1/glossary.py:14-20`).
  - **[Medio] Posible emisión duplicada de certificados** (`app/services/activity_service.py:103-133`): `issue_achievement_certificate` no verifica certificados existentes antes de emitir.
  - **[Medio] `GlossaryService.get_by_topic` mezcla tópicos distintos bajo `terms[0].topic`** por usar `ilike(f"%{topic}%")` (`app/repositories/activity_repo.py:95-100`).
  - **[Bajo] Fallos upstream silenciados como `0` puntos/progreso, falta paginación en glosario y código muerto (`list_by_level`)**.

---

### 2.8 `kronlearn-challenges-service` (Puerto 8030 — FastAPI)
- **Estado de endpoints:** Conectados a DB (`Challenge`) + `GET /available` (Profile + Levels) + notificación a `NOTIFICATIONS_URL`.
- **Hallazgos:**
  - **[Alto] Sin validación de rol de participante ni máquina de estados en `PATCH /{challenge_id}/status`** (`app/services/challenge_service.py:100-106`): El propio retador (`challenger_ref`) puede aceptar o rechazar su reto en nombre del retado (`challenged_ref`), y se puede pasar de `rejected`/`completed` de vuelta a `sent` o saltar `accepted`.
  - **[Bajo] Falta `max_length` en `ChallengeSendIn`**, falta paginación en `GET /me`, y existen archivos legacy muertos (`app/core/cors.py`, `app/models/base.py`, `app/utils/common.py` con segundo engine y `requests` síncrono).

---

### 2.9 `kronlearn-evaluation-service` (Puerto 8006 — FastAPI)
- **Estado de endpoints:** Conectados a DB (`evaluations`, `debate_prompts`, `debate_answers`) + `LLMGateway`. **`POST /api/v1/evaluation/appeal` está STUBBED** (retorna `202` sin persistir).
- **Hallazgos:**
  - **[Crítico] Rúbrica y umbral de aprobación controlados por el cliente** (`app/schemas/evaluation.py:40-46`, `app/services/ai_evaluator.py:131`): El estudiante puede enviar su propia `RubricSpec` con `passing_threshold: 0.0` o criterios manipulados para garantizar `objective_met: True`.
  - **[Alto] Prompt Injection y entradas sin límite** (`app/services/ai_evaluator.py:143-155, 217-226`, `app/schemas/evaluation.py:45`): `submission_text` sin `max_length` y sin delimitación en prompt, ni clamping de puntajes devueltos `[0, 100]`.
  - **[Medio] Violación de Transparencia de IA** (`app/services/ai_evaluator.py:92, 100`): Devuelve `target_agent="curriculum_engine"` en las respuestas al cliente.
  - **[Medio] Endpoint `/appeal` stubbed sin validación de propiedad ni persistencia** (`app/api/v1/evaluation.py:64-75`).
  - **[Medio] Bug en cálculo de pesos si el LLM altera `criterion_id`** (`app/services/ai_evaluator.py:163-167`), race condition en `get_or_create_debate`, y desajuste `async def` llamando a SQLAlchemy síncrono.
  - **[Bajo] Router de foro montado duplicado (`/api/v1/forum` y `/forum`), comodines `ILIKE` sin escapar**.

---

### 2.10 `kronlearn-coaching-service` (Puerto 8020 — FastAPI)
- **Estado de endpoints:** Conectados a DB (`coaching_user_context`, `coaching_conversation_turns`, `coaching_interactions`). Solo `/chat/continue` usa `LLMGateway`; `/chat/init`, `/coach` y `/feedback` devuelven plantillas estáticas.
- **Hallazgos:**
  - **[Alto] Prompt Injection en `system` prompt y campos sin `max_length`** (`app/services/coaching_service.py:97-103`, `app/schemas/coaching.py:29-61`): `display_name` y `current_topic` controlados por el usuario se interpolan directamente en el `system` prompt.
  - **[Medio] Race condition en creación de `CoachingUserContext`** (`app/repositories/coaching_repo.py:10-35`): `SELECT` + `INSERT` sin capturar `IntegrityError` falla con 500 en requests concurrentes iniciales.
  - **[Medio] Violación de Transparencia de IA y de idioma (`AGENTS.md`)** (`app/services/coaching_service.py:68`): Hardcodea `"Soy COACHING, tu acompañante de aprendizaje."` y la mayoría de endpoints ignoran idioma `en`.
  - **[Medio] Desajuste `async def` con SQLAlchemy síncrono** (`app/api/v1/coaching.py:26, 36`).
  - **[Bajo] Posible `AttributeError` si `llm_resp.content` es `None`** (`app/services/coaching_service.py:122`).

---

### 2.11 `kronlearn-gamification-service` (Puerto 8002 — FastAPI)
- **Estado de endpoints:** Conectados a DB (`user_points`).
- **Hallazgos:**
  - **[Crítico] Race condition / Lost Update en `PointsRepository.add_points`** (`app/repositories/base_repository.py:13-22`): Read-modify-write sin `FOR UPDATE` ni `INSERT ... ON CONFLICT DO UPDATE`; requests concurrentes pierden XP o lanzan `IntegrityError`.
  - **[Alto] Manipulación de XP: sin límites internos, saldos negativos ni idempotencia** (`app/api/v1/routes.py:14-17, 66-89`): `InternalPointsAddIn.points` sin cotas, permite `total_points < 0`, y reintentos duplican puntos por falta de `idempotency_key`.
  - **[Medio] `/ranking/admin` accesible sin rol admin** (`app/api/v1/routes.py:52-63`): Alias directo de `/ranking`, expone `user_ref`s a cualquier usuario.
  - **[Medio] Lógica rota en `POST /points/add`** (`app/api/v1/routes.py:37-49`): Suma los puntos al `user.user_ref` del propio admin porque `PointsAddIn` carece de `target_user_ref`.
  - **[Bajo/Medio] Falta `db_check_fn` en `/health`, falta `configure_json_logging`, `print()` con input sin sanitizar y código muerto**.

---

### 2.12 `kronlearn-certificates-service` (Puerto 8008 — FastAPI)
- **Estado de endpoints:** Conectados a DB (`certificates`, `certificate_credentials`, `certificate_audit_events`), Jinja2, WeasyPrint y W3C VC 2.0 / Open Badges 3.0.
- **Hallazgos:**
  - **[Crítico] IDOR en revocación de certificados** (`app/api/routes/certificates/routes_issue.py:33-42`): `POST /certificates/{code}/revoke` solo pide JWT válido sin verificar rol `admin` ni propiedad; cualquier usuario puede revocar cualquier certificado conociendo su código.
  - **[Crítico] Auto-emisión / Falsificación de certificados** (`app/api/routes/certificates/routes_issue.py:22-30`): `POST /certificates/` permite a cualquier estudiante emitir un certificado `mastery` con `evaluation_score=100.0` sin validar aprobación real en `evaluation-service` ni exigir `X-API-KEY` / rol `admin`.
  - **[Alto] Driver PostgreSQL incompatible (`psycopg2` vs `psycopg`)** (`app/core/config.py:43` vs `requirements.txt:4`): `DATABASE_URL` usa `postgresql+psycopg2://` pero solo está instalado `psycopg[binary]` (psycopg3); fallará al conectar con PostgreSQL.
  - **[Alto] CORS inseguro en modo `dev` por defecto** (`app/core/cors.py:11-20`): `allow_origins=["*"]` + `allow_credentials=True`.
  - **[Medio] Colisión cross-user de `idempotency_key`** (`app/models/certificate.py:37`, `app/repositories/certificate_repo.py:40-49`): Unicidad global sin filtrar por `user_ref` puede devolver el certificado de otro usuario.
  - **[Medio] Rate limiter en memoria no acotado** (`app/verification/rate_limiter.py:9-38`), firma HMAC opcional silenciosa, `async def` con DB síncrona, y falta `db_check_fn` / `configure_json_logging`.

---

## 3. Auditoría Detallada de Frontend (`frontend/kronlearn-app`)

### 3.1 Verificación de Flujos Funcionales (1 a 1)

| # | Flujo de Usuario | Estado | Evidencia y Problemas Detectados |
|---|---|---|---|
| 1 | **Landing / Raíz (`/`)** | **Parcial** | `app.routes.ts:12` redirige `/` a `/login` (sin landing pública). `login.page.html:6-41` viola transparencia IA ("Tres mentes artificiales", `COACHING`, `EVALUATION`, `CURRICULUM`). |
| 2 | **Auth (Login / Registro / Logout / Sesión)** | **Roto al recargar** | • **Sesión se pierde con `F5`:** `tokenStore` (`token.store.ts:12-26`) y `UserStore` (`user.store.ts:6-16`) viven solo en memoria; `AuthGuard` (`auth.guard.ts:14-31`) redirige a `/login` sin intentar `/auth/refresh/` o `/auth/me/`.<br>• **Refresh nunca invocado:** `error.interceptor.ts:18-30` no llama a `AuthService.refresh()`.<br>• **Logout incompleto:** `TopbarComponent.logout()` (`topbar.component.ts:113-116`) y `FatigueModalComponent.logout()` (`fatigue-modal.component.ts:53-57`) no llaman a `AuthService.logout()` ni limpian `tokenStore`.<br>• **Registro silencioso:** `register.page.ts:37` retorna sin mostrar errores de validación.<br>• **Borrado destructivo de `localStorage`:** `StorageUtil.clearLocal()` borra la preferencia de tema (`kronlearn.theme`). |
| 3 | **Onboarding / Perfil (`/profile/init`, `detect`, `finalize`)** | **Parcial / Con bugs** | • **Desajuste de clave `localStorage`:** `InitPage` guarda `'profile'` (`init.page.ts:134`) pero `FinalizePage` lee `'perfil'` (`finalize.page.ts:24`).<br>• **Fuga IP externa:** `InitPage.detectCountry()` llama directo a `https://ipapi.co/json/`.<br>• **Delays artificiales y `alert()` nativos:** `init.page.ts:105,122,143` y `detect.page.ts:57`. |
| 4 | **Dashboard (`/dashboard`) y Generador IA** | **Mockeado / Roto** | • **Generador IA en bucle:** `AiCourseGeneratorComponent.launchCourse()` (`ai-course-generator.component.ts:106-112`) navega a `/profile/init?topic=...`, pero `ProfileGuard` (`profile.guard.ts:15-37`) redirige de vuelta a `/dashboard` si ya existe perfil, e `InitPage` no lee los queryParams.<br>• **Métricas hardcodeadas:** `dashboard.page.html` y `dashboard.page.ts` muestran datos falsos (`4.7/5`, `89%`, `94%`, `87%`, `getMockRecommendations()`).<br>• **Chart.js muerto:** `renderChart()` busca `#evaluationProgressChart` inexistente en HTML.<br>• **Spinner infinito** si `checkProfileStatus()` recibe error != 404. |
| 5 | **Currículo y Cursos (`/cursos/list`, `niveles`, `workspace`)** | **Parcial** | • `workspace.page.ts:223-224` hardcodea segmento `'alfa'` y cae en `cursos[0]` si no encuentra el ID.<br>• `personalNotes` (`workspace.page.ts:195`) no se persiste ni se limpia al cambiar de nivel.<br>• `NivelesPage` sin estado de carga ni manejo de errores.<br>• `cursos.api.ts:83` lee `localStorage.getItem('token')` (siempre `null`). |
| 6 | **Evaluación de Nivel (`/cursos/niveles/:id/preguntas`, `resultado`)** | **Parcial** | • Llamadas reales, pero `preguntas.page.ts:164-175` inyecta fortalezas/recomendaciones mockeadas (`23% por encima del promedio`, `92% de asistencia`).<br>• Errores silenciados en `console.error` sin feedback al usuario. |
| 7 | **Práctica y Glosario (`/entrenamiento/list`, `:competencia`)** | **Parcial** | • API real (`entremaniento.api.ts` con typo en nombre de archivo). Sin estado de error UI en `ListPage` ni `DetailPage`. |
| 8 | **Actividades (`/actividad/list`, `play`)** | **Parcial / Riesgo Crash** | • `ActividadPlayPage.ngOnInit()` (`play.page.ts:44-45`) falla si `data` viene vacío.<br>• Validación solo en cliente sin envío de completitud/XP al backend.<br>• Solo Drag-and-Drop (`CdkDragDrop`), sin alternativa por clic o teclado. |
| 9 | **Evaluación por Rúbrica (`/evaluation/evaluate`, `generate-level`)** | **Mockeado / Roto** | • **`EvaluatePage` 100% Mockeado:** `evaluate.page.ts:55-66` descarta respuesta y error del API y siempre llama a `getMockEvaluationResult()`.<br>• `loading.set(false)` solo en `complete:` congela la UI ante errores HTTP en ambas páginas. |
| 10 | **Coaching IA y Fatiga (`/coaching/chats`)** | **Funcional (con deuda)** | • API real en `init()`/`continue()`. `fatigue()` hardcodea `name: 'Usuario'`.<br>• Expone nombre interno `COACHING` y usa `document.querySelector` directo. |
| 11 | **Foro de Discusión (`/discusion`)** | **Funcional (sin error UI)** | • API real, pero errores solo van a `console.error` sin notificación visual. |
| 12 | **Retos (`/challenges/my`, `send`)** | **Funcional** | • API real con toasts de carga y error. |
| 13 | **Gamificación (`/gamification/points`, `ranking`)** | **Funcional (menor)** | • `PointsPage` oculta errores mostrando `0`. `RankingPage` llama a `/ranking/admin` generando 403 -> redirección a `/forbidden` para alumnos. |
| 14 | **Certificados y Verificación (`/mis-certificaciones`, `/verify`)** | **Parcial (Desajuste ruta)** | • `CertificatesApi` usa `${services.certificates}/certificates/...` mientras `PublicVerifyPage` (`public-verify.page.ts:123`) usa `/api/v1/certificates/verify/...`.<br>• Descarga PDF y vista previa funcionan correctamente. |
| 15 | **Notificaciones (`/notifications/inbox`)** | **Parcial** | • `InboxPage` sin loading/error UI. Topbar cuenta leídas+no leídas en el badge y `markAll()` no tiene botón en el HTML. |
| 16 | **Configuración y Privacidad (`/settings/privacy`)** | **Funcional** | • Tema + aviso ARCO/ARCOP, exportación y borrado implementados con estados completos (falta diálogo de confirmación al borrar). |
| 17 | **Consola Admin (`/admin`, `/curriculum/*`)** | **ROTO (`NullInjectorError`)** | • `AdminConsolePage` (`admin-console.page.ts:288`) inyecta `EvaluationApi`, que **no tiene `providedIn: 'root'`** ni está en `providers` del componente, provocando crash inmediato.<br>• `GenerateRoutePage` usa `JSON.parse()` sin `try/catch`. |

### 3.2 Calidad de Código, Seguridad y SSR en Frontend
- **50 ocurrencias de `any`** en `src/app/**/*.ts`.
- **Riesgos SSR:** Uso directo de `localStorage`, `document.querySelector`, `document.addEventListener` y `window.history.state` sin guardas `isPlatformBrowser`. Durante `ng build`, el prerender ejecutó 7 veces la limpieza de sesión.
- **Nginx CSP (`nginx.conf:14, 83`):** Contiene `'unsafe-inline'` en `script-src` y `style-src`, y `Access-Control-Allow-Origin *`.
- **Sin `ErrorHandler` global** ni error boundaries por ruta.

---

## 4. Análisis de Usabilidad UX/UI (10 Heurísticas de Jakob Nielsen)

1. **Visibilidad del estado del sistema (Severidad Alta):** Formularios de registro silenciosos, pantallas sin estados de error (`Niveles`, `Inbox`, `Preguntas`, `Discusión`), spinners congelados en `Evaluate`/`GenerateLevel` y badge de notificaciones que suma notificaciones ya leídas.
2. **Coincidencia con el mundo real (Severidad Alta):** Se expone jerga técnica interna (`COACHING`, `EVALUATION`, `CURRICULUM`, `"Tres mentes artificiales"`) y rutas bilingües inconsistentes (`/cursos`, `/entrenamiento` vs `/evaluation`, `/settings/privacy`).
3. **Control y libertad del usuario (Severidad Crítica):** Recargar el navegador (`F5`) expulsa al usuario al login; el generador de cursos atrapa al estudiante en un bucle de redirección; las actividades solo permiten arrastrar y soltar sin alternativa.
4. **Consistencia y estándares (Severidad Alta):** Coexisten dos sistemas visuales incompatibles: la barra superior y vistas legacy usan emojis crudos (`🏠 📘 🧩 💬 ⚙️ 🛡️ 🌓`) y estilos inline, mientras las vistas nuevas usan el Design System `kl-*` e iconos Lucide. Además, el menú móvil omite Admin, Privacidad y Cambio de Tema.
5. **Prevención de errores (Severidad Crítica):** `SettingsPrivacyPage.confirmErase()` ejecuta el borrado irreversible de la cuenta al primer clic **sin modal de confirmación**. `GenerateRoutePage` crashea con JSON inválido.
6. **Reconocimiento antes que recuerdo (Severidad Media):** El topbar de escritorio usa botones solo con emojis sin etiquetas de texto visibles.
7. **Flexibilidad y eficiencia de uso (Severidad Media):** Falta botón "Marcar todas como leídas" en el popover de notificaciones y falta interacción por clic/teclado en actividades.
8. **Diseño estético y minimalista (Severidad Alta):** El Dashboard actual está saturado de tarjetas de marketing sobre arquitectura interna de IA, métricas simuladas y modales extensos con texto estático, ocultando lo que realmente importa al estudiante: *¿qué debo aprender hoy y cuál es mi siguiente paso?*
9. **Ayuda a reconocer, diagnosticar y recuperarse de errores (Severidad Media):** Uso de `alert()` nativo del navegador en onboarding y fallos silenciosos en consola.
10. **Accesibilidad (a11y) y Diseño Responsivo (Severidad Alta):** Elementos interactivos en `<div>` y `<span>` sin rol de botón ni soporte de teclado, inputs sin `<label>` asociado en login/registro, y modales en Dashboard sin `role="dialog"`, `aria-modal="true"`, trampa de foco ni cierre con `Escape`.

---

## 5. Visión de Producto: Nuevas Funcionalidades para el Siguiente Nivel

Para transformar KronLearn en una plataforma e-learning moderna, atractiva y altamente efectiva:

1. **Motor de Aprendizaje Activo y Retención:**
   - **Repaso Espaciado (Spaced Repetition / SM-2):** Flashcards adaptativas generadas automáticamente desde los conceptos fallados en evaluaciones y glosario.
   - **Laboratorio / Sandbox Interactivo:** Editor de código o simulador de casos embebido en el Workspace según la temática del curso, con ejecución segura y retroalimentación formativa.
   - **Notas de Estudio Persistentes y Marcadores:** Cuaderno por nivel sincronizado en backend con exportación a Markdown.
2. **Acompañamiento Pedagógico Socrático (Transparente):**
   - **Tutor Socrático Contextual:** En lugar de respuestas genéricas, guía al estudiante con pistas progresivas dentro de la lección actual sin revelar nomenclatura de agentes internos.
   - **Pausas Activas Inteligentes:** Detección real de fatiga conectada a micro-descansos guiados o cambio de modalidad (ej. de lectura a quiz rápido).
3. **Gamificación Significativa y Aprendizaje Social:**
   - **Rachas Diarias con *Streak Freeze*:** Meta diaria configurable (10, 20, 30 min) con protector de racha ganable por constancia.
   - **Retos 1v1 Verificados y Ligas Semanales:** Duelos asíncronos sobre un mismo nivel/tema con puntaje calculado en servidor y tableros semanales por cohorte (usando alias públicos, nunca `user_ref`).
   - **Revisión entre Pares (Peer Review):** Intercambio anónimo de soluciones abiertas con rúbricas guiadas.
4. **Credenciales, Portafolio y Empleabilidad:**
   - **Portafolio Público de Competencias:** Página pública compartible (`/u/:handle`) con cursos completados, habilidades verificadas e insignias Open Badges 3.0.
   - **Verificación One-Click y Meta Tags para LinkedIn:** Vista previa enriquecida (OpenGraph) al compartir certificados verificados.
5. **Analítica Real para Estudiantes y Creadores:**
   - **Mapa de Calor de Actividad y Radar de Competencias:** Visualización real (Chart.js conectado a DB) de fortalezas, brechas y tiempo invertido.
   - **Estudio de Creación Asistida:** Interfaz unificada para mentores/instructores para generar, editar y aprobar rúbricas, lecciones y bancos de preguntas sin editar JSON crudo.

---

## 6. Roadmap de Mejora y Evolución por Ciclos

### Ciclo 0 — Contención Crítica, Seguridad y Bloqueantes (P0)
*Objetivo: Eliminar vulnerabilidades explotables, roturas totales de pantalla y pérdida de sesión.*

- [x] **C0-01 (`learning-paths-service`):** Deduplicar `question_id` en `evaluate_level` (`levels_service.py:157-164`) para evitar inflación de puntaje al 100%.
- [x] **C0-02 (`learning-paths-service`):** Validar propiedad (`course.user_ref == user.user_ref`) y estado desbloqueado (`locked`) en `GET /{level_id}/questions` y `POST /evaluate`, y otorgar `POINTS_PER_LEVEL` solo en la primera aprobación.
- [x] **C0-03 (`evaluation-service`):** Prohibir `RubricSpec` arbitraria desde el cliente en `POST /evaluate-rubric`; cargar rúbrica autoritativa desde DB/curriculum-service y acotar `submission_text` + clamping `[0, 100]` contra prompt injection.
- [x] **C0-04 (`certificates-service`):** Restringir `POST /certificates/` (requerir `X-API-KEY` o rol `admin` + verificación de aprobación) y `POST /certificates/{code}/revoke` (requerir rol `admin` o autorización explícita).
- [x] **C0-05 (`certificates-service`):** Corregir `postgresql+psycopg2://` a `postgresql+psycopg://` en `app/core/config.py:43`.
- [x] **C0-06 (`gamification-service`):** Reemplazar read-modify-write en `PointsRepository.add_points` por upsert atómico (`ON CONFLICT DO UPDATE`) + tabla de ledger con `idempotency_key` y prohibir saldos negativos.
- [x] **C0-07 (`auth-service`):** Invocar `validate_password()` en `RegisterSerializer`, exigir `email` único, fallar al arrancar si `SECRET_KEY`/`POSTGRES_PASSWORD` son inseguros con `DEBUG=False`, y revocar `OutstandingToken` + limpiar cookies en `DELETE /auth/me/`.
- [x] **C0-08 (`learner-profile-service`):** Reemplazar validación trivial de `parental_consent_token` por verificación criptográfica firmada/persistida.
- [x] **C0-09 (`curriculum-service` & `challenges-service`):** Corregir IDOR en `PATCH /levels/{level_id}/approve` (usar `user.user_ref` o rol reviewer) y validar máquina de estados + rol de participante en `PATCH /challenges/{id}/status`.
- [x] **C0-10 (`frontend`):** Persistir sesión ante recargas (`F5`) mediante `APP_INITIALIZER` / `AuthGuard` llamando a `/auth/refresh/` o `/auth/me/` con `withCredentials: true`, e implementar refresh automático en `error.interceptor.ts` + logout completo en `TopbarComponent` y `FatigueModalComponent`.
- [x] **C0-11 (`frontend`):** Corregir crash `NullInjectorError` en `AdminConsolePage` agregando `EvaluationApi` a `providers` (o `providedIn: 'root'`), y agregar modal de confirmación obligatorio antes de `eraseMyAccount()` en `SettingsPrivacyPage`.
- [x] **C0-12 (`frontend` + `evaluation` + `coaching`):** Eliminar exposición de nombres (`COACHING`, `EVALUATION`, `CURRICULUM`) y topología de agentes en `evaluation-service`, `coaching-service`, `login.page.html` y `chats.page.ts` (la limpieza final de copy en `dashboard.page.html` queda vinculada a `C3-02`).

---

### Ciclo 1 — Estabilización Funcional de Flujos End-to-End (P1)
*Objetivo: Lograr que los 17 flujos de usuario funcionen de principio a fin con datos reales.*

- [x] **C1-01 (`frontend` + `evaluation-service`):** Conectar `EvaluatePage` a la respuesta real del backend (eliminar `getMockEvaluationResult()`), corregir `loading.set(false)` en callbacks `error:` de `EvaluatePage` y `GenerateLevelPage`, y persistir apelaciones en `POST /evaluation/appeal`.
- [x] **C1-02 (`frontend` + `curriculum-service`):** Reparar `AiCourseGeneratorComponent` para usuarios existentes (llamada directa a `routes/generate` + `courses/materialize` sin pasar por `ProfileGuard`), persistir título recalibrado en `recalibrate_course`, y guardar `learning_goals` vacío con fallback seguro.
- [x] **C1-03 (`activities-service`):** Corregir `get_progress_summary` para iterar sobre `CourseTreeOut.levels` reales en vez de asumir lista plana, y hacer idempotente `issue_achievement_certificate`.
- [x] **C1-04 (`learning-paths-service`):** Generar/sembrar preguntas en `materialize_blueprint` y proteger contra blueprints sin niveles; cablear `POST /levels/{user_ref}/generate-next` a DB.
- [x] **C1-05 (`frontend` onboarding):** Unificar clave `localStorage` (`'profile'`), eliminar tracker externo `ipapi.co` y `setTimeout`/`alert()`, y agregar redirección segura en `DetectPage` cuando no hay escenarios.
- [x] **C1-06 (`frontend` cursos, actividades y verificación):** Leer segmento real en `CourseWorkspacePage`, corregir desajuste de URL en `PublicVerifyPage`, y agregar guarda de array vacío en `ActividadPlayPage`.
- [x] **C1-07 (`auth-service`):** Hacer que `RefreshView` lea/rote cookies `HttpOnly` y `LogoutView` elimine cookies; reemplazar `requests.post` síncrono en registro por despacho asíncrono no bloqueante.
- [x] **C1-08 (`curriculum-service`):** Omitir `correct_option` en `QuickTrainingOut` y crear `POST /api/v1/training/{id}/answer` para evaluación en servidor.

---

### Ciclo 2 — Hardening, Observabilidad y Calidad de Código (P1/P2)
*Objetivo: Estandarizar todos los servicios sobre `kronlearn-shared`, blindar infraestructura y elevar cobertura de tests.*

- [x] **C2-01 (`kronlearn-shared`):** Corregir `user_ref=safe_user_ref` en fallbacks de `LLMGateway`, mover API key de Gemini al header `x-goog-api-key`, capturar errores JSON/indexado en proveedores, acotar `self.traces` con `deque`, ocultar `str(exc)` en `/ready`, usar HKDF y exigir `PII_*` en producción.
- [x] **C2-02 (Estandarización de servicios):** Migrar `notifications-service` y `certificates-service` a `kronlearn_shared.cors.build_cors_config`; activar `configure_json_logging`, `CorrelationIdMiddleware` y `db_check_fn` en `gamification`, `certificates` y `notifications`.
- [x] **C2-03 (Limpieza de DB y Concurrencia):** Eliminar engine duplicado en `notifications/utils/common.py`; corregir `async def` llamando a SQLAlchemy síncrono en `coaching` y `certificates`; capturar `IntegrityError` en `coaching_repo.get_or_create_context` y hacer atómico `init_profile`.
- [x] **C2-04 (Privacidad y Cifrado):** Cifrar `full_name`/`country` en `learner-profile-service` con `FieldEncryptor`, revocar todas las filas activas previas en `revoke_consent`, y agregar paginación + ACK al outbox.
- [x] **C2-05 (Paginación y Validación):** Agregar `limit`/`offset` y `max_length` consistentes en `curriculum` y `challenges`; corregir `PointsAddIn` agregando `target_user_ref` y proteger `/ranking/admin` con scope `admin`.
- [x] **C2-06 (Frontend Calidad & SSR):** Guardas SSR en `FatigueMonitorService`/`FatigueModalComponent`, `GlobalErrorHandler` registrado en `app.config.ts`, endurecimiento de `nginx.conf` (sin `'unsafe-inline'` en `script-src` ni wildcard CORS) y corrección de `ruff` `B011`.
- [ ] **C2-07 (Testing):** Ampliar suites de pruebas en los 11 microservicios (casos 401/403, concurrencia, fallbacks LLM) y agregar tests E2E/unitarios de flujos críticos en `kronlearn-app` (parcialmente avanzado en `learning-paths`, `certificates`, `gamification`, `curriculum` y `activities`).

---

### Ciclo 3 — Rediseño UX/UI y Accesibilidad WCAG AA (P2)
*Objetivo: Ofrecer una interfaz coherente, limpia, accesible y centrada en el estudiante.*

- [x] **C3-01 (Unificación Visual del Shell):** Reemplazar emojis y estilos inline en `TopbarComponent` por iconos Lucide y etiquetas visibles; unificar menú móvil con Administración, Privacidad y Tema.
- [x] **C3-02 (Dashboard Accionable y Real):** Eliminar tarjetas de arquitectura IA y métricas mockeadas en `DashboardPage`; mostrar tarjetas orientadas al estudiante con datos reales (`stats()`, `cursos()`, `certStats()`) y resolver carga infinita ante error.
- [x] **C3-03 (Estados de UI y Feedback):** Implementar estados `loading`/`error` en `InboxPage`, errores inline en `RegisterPage` y botón "Marcar todas" + conteo exclusivo de no leídas en `TopbarComponent`.
- [x] **C3-04 (Accesibilidad WCAG AA):** Convertir acciones en `<div>`/`<span>` a `<button>`, añadir `role="dialog"`/`aria-modal="true"` y cierre con `Escape` en modales, y habilitar selección por clic/teclado en `ActividadPlayPage`.
- [x] **C3-05 (Consistencia de Rutas e Idioma):** Añadir alias de rutas unificadas (`/courses`, `/practice`, `/settings`) en `app.routes.ts`.

---

### Ciclo 4 — Evolución de Producto: Engagement y Aprendizaje Activo (P3)
*Objetivo: Diferenciar KronLearn con mecánicas modernas de retención y práctica real.*

- [x] **C4-01 (Notas Persistentes):** Persistencia por nivel en `CourseWorkspacePage` (`kronlearn.notes.<courseId>.<levelId>`) con exportación a `.md`.
- [x] **C4-02 (Repaso Espaciado SM-2):** Módulo `FlashcardsPage` (`/entrenamiento/flashcards`) con algoritmo SuperMemo-2 (`applySm2`) alimentado por el glosario.
- [x] **C4-03 (Rachas y Metas Diarias):** Endpoints `GET /api/v1/gamification/streak/me` y `POST /api/v1/gamification/streak/checkin` en `gamification-service` con *streak freeze* e historial de fechas activas.
- [x] **C4-04 (Portafolio Público y Open Badges):** Página pública `/u/:handle` (`PublicPortfolioPage`) con metadatos OpenGraph dinámicos y enlace de verificación.
- [x] **C4-05 (Landing Pública Atractiva):** `LandingPage` en `/` con propuesta de valor, pilares y explorador interactivo de temáticas.

---

### Ciclo 5 — Ecosistema Avanzado y Escalabilidad (P4)
*Objetivo: Escalar capacidades interactivas, sociales y de autoría.*

- [x] **C5-01 (Sandbox Interactivo):** `InteractiveSandboxComponent` embebido en `CourseWorkspacePage` con evaluación formativa por rúbrica.
- [x] **C5-02 (Retos 1v1 Verificados y Ligas):** Endpoints `POST /challenges/{id}/submit-score` y `GET /challenges/leagues/weekly` anonimizados con `pseudonymize_ref`.
- [x] **C5-03 (Estudio de Creación Asistida):** `CourseAuthoringStudioComponent` en `AdminConsolePage` para publicar cursos, niveles y preguntas sin JSON crudo.
- [x] **C5-04 (Analítica de Retención y Peer Review):** Endpoints `GET /evaluation/analytics/competencies` y `POST /evaluation/peer-review` en `evaluation-service`.
