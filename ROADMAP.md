# Roadmap de KronLearn (`ROADMAP.md`)

Única hoja de ruta oficial del ecosistema **KronLearn**. Concentra todas las etapas pendientes de infraestructura, calidad, arquitectura, cumplimiento y lanzamiento.

---

## Etapa 1 — Cierre Operativo de KronIAM (actual)
- [ ] **Prueba en vivo contra `blandskron/kroniam:1.1.0`**: levantar el stack local con `npm run up`, completar la contraseña del propietario mediante el enlace de primer arranque y validar login, `/auth/callback`, recarga F5 (`prompt=none`), roles (`admin`/`instructor`/`user`), cierre de sesión y revocación/suspensión inmediata.
- [x] **E2E HTTP sobre introspección KronIAM**: migrados [`tests/e2e_http/run_gamification_privacy.py`](tests/e2e_http/run_gamification_privacy.py) y [`tests/e2e_http/run_arco_cascade.py`](tests/e2e_http/run_arco_cascade.py) al stub HTTP RFC 7662 [`tests/e2e_http/kroniam_stub.py`](tests/e2e_http/kroniam_stub.py) (sin claves RS256 locales), validado con [`tests/e2e_http/test_kroniam_stub.py`](tests/e2e_http/test_kroniam_stub.py).

## Etapa 2 — Calidad Continua de Frontend y CI
- [x] **Vitest 100 % en verde**: corregidos los fallos preexistentes en `frontend/kronlearn-app` (`author.guard`, `course-editor`, `cursos.api`, `inbox.page` / `NotificationsStore`, `init.page`, `notifications-panel`; **51/51 archivos, 149/149 pruebas**) y activados `typecheck`, `lint` y `test:ci` como gates bloqueantes en [`.github/workflows/kronlearn-ci.yml`](.github/workflows/kronlearn-ci.yml).
- [x] **Playwright E2E y capturas actualizadas**: ejecutada la suite completa (**49/49 pruebas en verde**, incluida accesibilidad `a11y.spec.ts` en tema claro y oscuro) sobre los mocks de KronIAM, corregida la región viva `toast-global` y renovadas las capturas públicas (`docs/screenshots/02-login.png`, `03-registro.png`, `04-recuperar-contrasena.png`).
- [x] **Higiene de dependencias y lint**: resuelta la vulnerabilidad de producción `parse5` (`npm audit --omit=dev`: **0 vulnerabilidades**, gate bloqueante en CI), eliminadas las 32 advertencias de ESLint (**0 errores, 0 advertencias**, `--max-warnings=0` en CI) y retiradas las vistas obsoletas `cursos/niveles/` y `cursos/resultado/`. (Las alertas remanentes solo en `devDependencies` corresponden a la futura migración mayor Angular 22 / Vitest 5).

## Etapa 3 — Identidad de Servicios, Multi-Organización y Escalado
- [ ] **Cuentas de servicio/agente en KronIAM 1.1.0**: migrar progresivamente `INTERNAL_API_KEYS` estáticas a `client_credentials` + `subject_type` de KronIAM para llamadas internas y tareas `ops`.
- [ ] **Aislamiento multi-organización (B2B/instituciones)**: propagar `organization` (ya presente en `AuthUser` y `UserStore`) al catálogo de cursos, rankings y consola de administración cuando se habiliten múltiples organizaciones.
- [x] **Retiro definitivo del fallback RS256 de pruebas**: migradas las fixtures unitarias de los 10 servicios FastAPI y `backend/shared` al stub RFC 7662 en memoria `kronlearn_shared.security.testing.KronIAMMock`, retirados `security/jwt.py`, `certificates/.../key_loader.py`, `JWT_PUBLIC_KEY*` y la dependencia `PyJWT`.
- [ ] **Escalado multi-réplica**: mover rate limiting y caché de ranking (hoy en memoria por réplica en `backend/gamification`) a Redis, fijar versiones exactas en `requirements.txt` de cada servicio y agregar tarea programada de avisos por racha en riesgo.
- [x] **Limpieza interna en `backend/gamification`**: renombrados los módulos heredados `base_model.py` → `gamification.py`, `base_repository.py` → `points_repository.py` y `base_schema.py` → `gamification.py`.

## Etapa 4 — Salida a Producción, Cumplimiento y Versión `1.0.0`
- [ ] **KronIAM en producción con TLS**: desplegar KronIAM detrás de Caddy/TLS con PostgreSQL dedicado ([guía oficial](https://github.com/Blandskron/KronIAM/blob/main/docs/guias/produccion.md)), definir `KRONIAM_ALLOWED_ORGANIZATIONS` / `KRONIAM_ADMIN_SUBS` y evaluar `first_party = true` para experiencia de marca propia.
- [ ] **Cierre jurídico/organizacional de privacidad**: completar las obligaciones humanas pendientes listadas en [`PRIVACY.md`](PRIVACY.md) (Controller/Processor, DPO, DPA/SCCs o modo `strict-local`, textos legales, DPIA ISO 29134 y protocolo de brechas 72 h).
- [ ] **Revisión humana de certificados heredados**: ejecutar el informe SQL documentado en [`RUNBOOK.md`](RUNBOOK.md) sobre certificados emitidos en cursos de autoría anteriores al Ciclo 0 y decidir su vigencia.
- [ ] **Lanzamiento `v1.0.0`**: congelar contratos, cerrar `CHANGELOG.md` y activar flujo por ramas y revisión obligatoria hacia `main`.
