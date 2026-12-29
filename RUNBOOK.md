# Runbook Operativo (`RUNBOOK.md`)

Guía operativa para provisión, diagnóstico, rollback y recuperación del ecosistema **KronLearn**.

---

## 1. Provisión Independiente de Base de Datos (`db/`)
La base de datos `kronlearn_db` (46 tablas del esquema unificado, 21 migraciones Alembic) se crea y migra **antes** de iniciar los microservicios:

```bash
# Instalar esquema completo (Alembic head)
PYTHONPATH=db python db/scripts/db_manager.py install

# Verificar estado actual de migraciones
PYTHONPATH=db python db/scripts/db_manager.py status

# Exportar SQL legible (install y rollback)
PYTHONPATH=db python db/scripts/db_manager.py export-sql
# Salidas: db/sql/schema_up.sql y db/sql/schema_down.sql
```

### Migraciones destructivas (aprobación humana)
- `0015_profile_status_outbox`: borra los eventos `profile.*` del outbox (no se recuperan con el downgrade).
- `0016_drop_orphan_tables`: elimina `user_course_progress` y `ai_traces`; el downgrade las recrea vacías. Antes de aplicarla en producción, respaldar ambas tablas (`pg_dump -t user_course_progress -t ai_traces`).
- `0018_learning_paths_consistency`: **destructiva**. Elimina `rubrics` y `rubric_criteria` (la rúbrica vive en el blueprint de curriculum) y renumera niveles con orden repetido antes de crear la unicidad `(course_id, order_index)`. Respaldar antes: `pg_dump -t rubrics -t rubric_criteria -t course_levels`. El downgrade recrea las rúbricas vacías.
- `0019_learning_paths_catalog`: no destructiva. Crea `catalog_courses`, `catalog_course_versions`, `catalog_enrollments` y `certificate_reviews` para el catálogo de instructores. El downgrade las elimina con su contenido (las copias de los estudiantes quedan en `courses`).
- `0020_notifications_reliability`: no destructiva. Agrega `issuer`, `idempotency_key` y `read_at` a `notifications`, el índice único `(issuer, user_ref, idempotency_key)` y el índice `(user_ref, is_read, created_at)` (reemplaza a `ix_notifications_user_ref`), y acota `user_ref` a 128 caracteres (se detiene sin cambios si algún valor es más largo). El downgrade quita las columnas nuevas con su contenido.
- `0021_kroniam_user_identities`: no destructiva. Crea `user_identities` con unicidad `(issuer, subject)`, `user_ref` y `legacy_user_ref` para trazabilidad de identidad con KronIAM sin vincular nunca por correo. El downgrade elimina la tabla sin afectar el resto de tablas del usuario.

### Migración de usuarios existentes hacia KronIAM (`user_ref`)
Para instalaciones con datos previos al retiro de `kronlearn-auth-service` (donde `user_ref` almacenaba el entero `auth_user.id`):
1. Exportar el mapeo verificado por operador (`legacy_user_ref`, `kroniam_sub`, `issuer`, `organization_id`) a un JSON (sin auto-vincular por correo).
2. Ejecutar primero un ensayo sin escrituras:
   ```bash
   PYTHONPATH=db DATABASE_URL=... python db/scripts/migrate_user_refs_to_kroniam.py --mapping mapping.json --dry-run
   ```
3. Tras validar ausencia de colisiones y conteo de filas, ejecutar sin `--dry-run` dentro de una ventana de mantenimiento (transaccional e idempotente; registra cada vínculo en `user_identities`).
- `0017_level_question_integrity`: migración de datos. Rebaraja las opciones de todas las preguntas (cambia la letra correcta, no la opción correcta) y marca el origen de cada curso. Un estudiante con un cuestionario abierto durante el despliegue debe recargarlo. El downgrade no restaura el orden anterior.

### learning-paths: tareas de operación
- **Completado único de cursos antiguos** (después de `0018`): `docker compose exec levels python -m app.scripts.complete_courses`. Lleva los cursos de blueprint a 10 lecciones de 10 preguntas; antes lo hacía cada lectura. Es idempotente.
- **Reintentar sincronizaciones con activities**: `POST /api/v1/levels/internal/sync/retry` con token Bearer `client_credentials` de `svc-ops` (rol `service.ops`) o respaldo `X-API-KEY` con la clave `ops:` (red interna; nginx bloquea `/internal/`). Responde `{attempted, synced, failed}`; la métrica `kronlearn_learning_paths_activity_syncs_total{outcome="failed"}` indica cuándo hace falta.
- **Catálogo de instructores (Ciclo 5)**: autores = `AUTHORING_ROLES` en levels y el rol `instructor` o `admin` concedido en KronIAM dentro de la organización autorizada (`KRONIAM_ALLOWED_ORGANIZATIONS` o `KRONIAM_ADMIN_SUBS`). Aprobar un certificado lo emite con la cuenta de servicio `svc-levels` (`service.levels`) o el respaldo `levels:` de `INTERNAL_API_KEYS` (sin el token del estudiante). Revisiones atrasadas: `SELECT catalog_course_id, count(*) FROM certificate_reviews WHERE status = 'pending' GROUP BY 1;`.
- **Preguntas generadas (Ciclo 3)**: evaluation escribe las preguntas al materializar; necesita la identidad `service.levels` (`svc-levels`, o el respaldo `levels:` en `INTERNAL_API_KEYS`) y un proveedor LLM configurado. Si `kronlearn_learning_paths_level_questions_total{source="template"}` sube, revisar el proveedor de evaluation: esos cursos quedan como práctica (sin puntos ni certificado). Cuando evaluation vuelva a tener modelo, regenerar: `docker compose exec levels python -m app.scripts.regenerate_questions 50` (o `POST /api/v1/levels/internal/questions/regenerate` con token `svc-ops` o clave `ops:`). Solo cambia niveles que nadie rindió. Cursos por origen de preguntas: `SELECT generation_metadata->>'question_source' AS origen, count(*) FROM courses GROUP BY 1;` (`NULL` = curso anterior al Ciclo 3, conserva su condición).

### Certificados emitidos desde cursos de autoría (revisión, auditoría learning-paths)
Antes del Ciclo 0, cualquier usuario podía crear un curso propio y certificarlo. Para decidir si se revocan, este informe lista los certificados de cursos sin rúbrica (después de `0017` son los de origen `authoring`):

```sql
SELECT ucc.user_ref, c.title, ucc.certificate_code, ucc.completed_at
FROM user_course_completions ucc
JOIN courses c ON c.id = ucc.course_id
WHERE ucc.certificate_code IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM course_levels cl WHERE cl.course_id = c.id AND cl.rubric_id IS NOT NULL)
ORDER BY ucc.completed_at;
```
La revocación se hace en certificates y requiere aprobación humana.

### Rollback de Migraciones
```bash
# Revertir la última migración
PYTHONPATH=db python db/scripts/db_manager.py rollback --target -1

# Revertir completamente hasta base (requiere aprobación humana en producción)
PYTHONPATH=db python db/scripts/db_manager.py rollback --target base
```

---

## 2. Arranque del Ecosistema (Docker Compose)
```bash
cp .env.example .env
# Completar POSTGRES_PASSWORD y GROQ_API_KEY (o usar perfil local-ai con Ollama)
docker compose --env-file .env -f deploy/docker-compose.yml up --build -d

# Modo 100% local sin APIs externas (incluye Ollama)
docker compose --env-file .env -f deploy/docker-compose.yml --profile local-ai up --build -d
```

> **Autenticación con KronIAM (`blandskron/kroniam:1.1.0`)**: `npm run up` (`scripts/up.ps1`) levanta `mailpit` y `kroniam`, ejecuta `/kit/preparar.sh` para registrar `kroniam/app.toml` (`first_party = true`, cliente `frontend` PKCE, cliente `api` de introspección RFC 7662 y las 11 cuentas de servicio `svc-*` con roles de mínimo privilegio `service.*`) y aplicar `kroniam/capabilities.toml` (`email`, `signup` y `recovery`), escribe `kroniam/app.env` y sincroniza `KRONIAM_FRONTEND_CLIENT_ID`, `KRONIAM_API_CLIENT_ID`, `KRONIAM_API_CLIENT_SECRET` y los pares `KRONIAM_SVC_<SERVICIO>_CLIENT_ID`/`SECRET` en `.env` (inyectando a cada microservicio únicamente su propia credencial `KRONIAM_SERVICE_CLIENT_ID`/`SECRET`). En el primer arranque se muestra un enlace de un solo uso (15 min) para que el propietario elija su contraseña. También se puede levantar KronIAM de forma independiente con `sh kroniam/kroniam.sh tu@correo.org` o `powershell -ExecutionPolicy Bypass -File kroniam/kroniam.ps1 tu@correo.org`.
>
> **Producción con TLS**: el despliegue local de KronIAM usa HTTP, SQLite y Mailpit solo para desarrollo. Antes de publicar para personas reales, despliega KronIAM con HTTPS/TLS, PostgreSQL dedicado y SMTP real según https://github.com/Blandskron/KronIAM/blob/main/docs/guias/produccion.md (bloqueando `/console/` y `/django-admin/` hacia internet) y revisa sus límites en https://github.com/Blandskron/KronIAM/blob/main/SECURITY.md.

- **Frontend:** `http://localhost:4200`.
- **Bandeja de correo local (Mailpit):** `http://localhost:8025` (recibe correos de registro y recuperación en desarrollo).
- **Consola KronIAM:** `http://localhost:8080`.
- **PostgreSQL desde el host:** `localhost:5433` por defecto (`POSTGRES_HOST_PORT`), para no chocar con una instancia local en `5432`.
- `deploy/docker-compose.yml` orquesta PostgreSQL 16, Mailpit, KronIAM (`blandskron/kroniam:1.1.0`), los 10 microservicios FastAPI y el frontend.

---

## 3. Verificación de Salud y Quality Gates
- **Salud de servicios FastAPI**: `GET /health` y `GET /ready` en cada puerto (`8001`–`8030`), y `GET http://localhost:8080/health/ready` en KronIAM.
- **Gobernanza y seguridad KronForge**: `npx --yes kronforge validate .` y `npx --yes kronforge score .`.
- **Pruebas unitarias/integración**:
  - `PYTHONPATH=db python -m pytest db/tests -v`
  - `PYTHONPATH=backend/shared;db python -m pytest backend/shared/tests -v`

---

## 3.1 Integración continua (`.github/workflows/kronlearn-ci.yml`)
| Job | Qué cubre |
| --- | --- |
| `kronforge-governance` | Gobernanza y secretos del repositorio: `npx --yes kronforge validate .` y `npx --yes kronforge score .` |
| `backend-and-db-tests` | Ruff (`backend db tests`), Bandit (`backend db`), `db/tests`, `backend/shared/tests`, `tests/e2e_http/test_kroniam_stub.py` y las suites pytest de los 10 servicios FastAPI (`KronIAMMock`, sin RS256 ni `PyJWT`) |
| `frontend-build` | `npm ci`, `typecheck`, `lint --max-warnings=0`, `test:ci` (Vitest), `npm audit --omit=dev --audit-level=high` y `ng build` (Browser + SSR) |
| `db-postgres-lifecycle` | Ciclo completo `db_manager.py install`, `status` y `rollback --target base` sobre PostgreSQL 16 |

Ejecución local adicional:
- **Playwright E2E y accesibilidad WCAG 2.2 AA (`axe`, tema claro y oscuro)**: `npm --prefix frontend/kronlearn-app run e2e` (con mocks de contrato; contra el stack Docker usar `KRONLEARN_E2E_URL=http://localhost:4200 npm run e2e`).
- **E2E HTTP y concurrencia sobre PostgreSQL 16**: `E2E_PG_HOST=... E2E_PG_PASSWORD=... python tests/e2e_http/run_gamification_privacy.py` y `run_arco_cascade.py` (borran y recrean la base `E2E_DB`, que debe terminar en `_e2e`; autentican los 10 servicios con [`tests/e2e_http/kroniam_stub.py`](tests/e2e_http/kroniam_stub.py)). Concurrencia PG en `gamification` y `notifications` vía `KRONLEARN_TEST_POSTGRES_URL`.

## 4. Incidentes Comunes
| Síntoma | Causa probable | Acción de recuperación |
| --- | --- | --- |
| `429` o caída de proveedor LLM remoto | Límite de tasa en Groq/API externa | `LLMGateway` conmuta automáticamente a `ollama` o `deterministic` según `LLM_FALLBACK_CHAIN`. |
| Error `UndefinedTable` al iniciar servicio | BD no migrada previamente | Ejecutar `PYTHONPATH=db python db/scripts/db_manager.py install` o verificar contenedor `db-migrate`. |
| Cursos nuevos sin certificado y con "preguntas de respaldo" | evaluation no pudo escribir preguntas (sin proveedor LLM, tiempo agotado o `403` por falta de la clave `levels:`) | Revisar logs de levels ("evaluation no generó preguntas"), `INTERNAL_API_KEYS` y `QUESTION_GENERATION_*` en levels y evaluation; después correr `app.scripts.regenerate_questions`. |
| Un curso del catálogo no muestra la lectura de sus lecciones | activities no respondió al inscribirse (`sync_status=failed`) | `POST /api/v1/levels/internal/sync/retry` con la clave `ops:`; la métrica `activity_syncs_total{outcome="failed"}` lo señala. |
| `503` en `/ready` | PostgreSQL inaccesible | Verificar `DATABASE_URL` y estado del servicio `postgres`. |
| `429` en `points/add-internal` | Un servicio superó `POINTS_DAILY_CAP_PER_ISSUER` para un usuario | Revisar `points_award_rejections` por `issuer_service`; si es legítimo, subir el tope o hacer un ajuste administrativo con motivo. |
| Supresión `partial` en `DELETE /privacy/me` | Algún servicio no respondió | Queda un evento `privacy.user_erasure_requested` pendiente; ejecutar `POST /api/v1/privacy/internal/erasure/retry` en profile (con `X-API-KEY`) hasta que el DSAR quede `completed`. |


---

## 4.1 Tareas programadas
| Tarea | Frecuencia | Comando |
| --- | --- | --- |
| Retención de datos | Diaria | `DATABASE_URL=... python db/scripts/retention_manager.py` (primero con `--dry-run`) |
| Limpieza de `user_ref` de terceros en avisos antiguos | Una vez, con aprobación humana | `pg_dump -t notifications` y luego `DATABASE_URL=... python db/scripts/retention_manager.py --scrub-notification-refs --dry-run`; sin `--dry-run` para aplicar (irreversible) |
| Reintento de supresiones parciales | Cada hora | `curl -X POST -H "Authorization: Bearer <token_svc_ops>" http://profile:8001/api/v1/privacy/internal/erasure/retry?limit=50` (o respaldo `-H "X-API-KEY: profile:<secreto>"`) |

## 5. Protocolo de Respuesta a Incidentes y Brechas de Privacidad (72h)
Conforme a **GDPR Art. 33–34** y **Ley N° 21.719** (Agencia de Protección de Datos Personales):
1. **Detección y Contención (0–4h)**: Identificar alcance vía `X-Trace-ID` y `privacy_audit_logs`; revocar claves comprometidas (secretos de clientes `api` y `svc-*` en KronIAM, `INTERNAL_API_KEYS` y `PII_ENCRYPTION_KEY`) con aprobación humana.
2. **Evaluación de Riesgo (4–24h)**: Determinar categorías de PII afectadas, volumen de titulares y si los datos estaban cifrados (`FieldEncryptor`) o seudonimizados (`pseudonymize_ref`).
3. **Notificación Regulatoria y a Titulares (≤ 72h)**: Reportar a la autoridad competente cuando exista riesgo para derechos/libertades y notificar a titulares afectados si el riesgo es alto, siguiendo `SECURITY.md`.
