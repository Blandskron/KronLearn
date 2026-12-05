# Runbook Operativo (`RUNBOOK.md`)

Guía operativa para provisión, diagnóstico, rollback y recuperación del ecosistema **KronLearn**.

---

## 1. Provisión Independiente de Base de Datos (`db/`)
La base de datos `kronlearn_db` (42 tablas del esquema unificado) se crea y migra **antes** de iniciar los microservicios:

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

> El servicio `auth` ejecuta automáticamente `migrate` y `ensure_superuser` al iniciar (`admin_kron` en grupo `admin`).

---

## 3. Verificación de Salud y Quality Gates
- **Salud de servicios FastAPI**: `GET /health` y `GET /ready` en cada puerto (`8001`–`8030`).
- **Gobernanza y seguridad KronForge**: `npx --yes kronforge validate .` y `npx --yes kronforge score .`.
- **Pruebas unitarias/integración**:
  - `PYTHONPATH=db python -m pytest db/tests -v`
  - `PYTHONPATH=backend/kronlearn-shared;db python -m pytest backend/kronlearn-shared/tests -v`
  - `USE_SQLITE=1 python backend/kronlearn-auth-service/manage.py test accounts`

---

## 3.1 Integración continua (`.github/workflows/kronlearn-ci.yml`)
| Job | Qué cubre |
| --- | --- |
| `backend-and-db-tests` | Ruff, Bandit y las suites de `db/`, shared y los 11 servicios (SQLite), con pruebas de contrato de gamification |
| `gamification-postgres` | Suite de gamification sobre PostgreSQL 16: bloqueos, claves únicas y tope diario con concurrencia real |
| `e2e-http-privacy` | `tests/e2e_http/`: 10 servicios reales (uvicorn) sobre PostgreSQL; tope diario, ocultarse del ranking y la cascada ARCO completa |
| `frontend-quality` | `npm run lint`, `typecheck`, `test:ci` (Vitest), `npm audit` de producción (bloquea) y build |
| `frontend-e2e` | Playwright con mocks de contrato (gamificación, privacidad, smoke) y axe WCAG 2.2 AA en tema claro y oscuro |

Local, contra el stack Docker: `cd frontend/kronlearn-app && KRONLEARN_E2E_URL=http://localhost:8080 npm run e2e`. Las E2E HTTP: `E2E_PG_HOST=... E2E_PG_PASSWORD=... python tests/e2e_http/run_gamification_privacy.py` (borra y recrea la base `E2E_DB`, que debe terminar en `_e2e`).

## 4. Incidentes Comunes
| Síntoma | Causa probable | Acción de recuperación |
| --- | --- | --- |
| `429` o caída de proveedor LLM remoto | Límite de tasa en Groq/API externa | `LLMGateway` conmuta automáticamente a `ollama` o `deterministic` según `LLM_FALLBACK_CHAIN`. |
| Error `UndefinedTable` al iniciar servicio | BD no migrada previamente | Ejecutar `PYTHONPATH=db python db/scripts/db_manager.py install` o verificar contenedor `db-migrate`. |
| `503` en `/ready` | PostgreSQL inaccesible | Verificar `DATABASE_URL` y estado del servicio `postgres`. |
| `429` en `points/add-internal` | Un servicio superó `POINTS_DAILY_CAP_PER_ISSUER` para un usuario | Revisar `points_award_rejections` por `issuer_service`; si es legítimo, subir el tope o hacer un ajuste administrativo con motivo. |
| Supresión `partial` en `DELETE /privacy/me` | Algún servicio no respondió | Queda un evento `privacy.user_erasure_requested` pendiente; ejecutar `POST /api/v1/privacy/internal/erasure/retry` en profile (con `X-API-KEY`) hasta que el DSAR quede `completed`. |


---

## 4.1 Tareas programadas
| Tarea | Frecuencia | Comando |
| --- | --- | --- |
| Retención de datos | Diaria | `DATABASE_URL=... python db/scripts/retention_manager.py` (primero con `--dry-run`) |
| Reintento de supresiones parciales | Cada hora | `curl -X POST -H "X-API-KEY: profile:<secreto>" http://profile:8001/api/v1/privacy/internal/erasure/retry?limit=50` |

## 5. Protocolo de Respuesta a Incidentes y Brechas de Privacidad (72h)
Conforme a **GDPR Art. 33–34** y **Ley N° 21.719** (Agencia de Protección de Datos Personales):
1. **Detección y Contención (0–4h)**: Identificar alcance vía `X-Trace-ID` y `privacy_audit_logs`; revocar claves comprometidas (`INTERNAL_API_KEYS`, rotación de `JWT_PRIVATE_KEY` y `PII_ENCRYPTION_KEY`) con aprobación humana.
2. **Evaluación de Riesgo (4–24h)**: Determinar categorías de PII afectadas, volumen de titulares y si los datos estaban cifrados (`FieldEncryptor`) o seudonimizados (`pseudonymize_ref`).
3. **Notificación Regulatoria y a Titulares (≤ 72h)**: Reportar a la autoridad competente cuando exista riesgo para derechos/libertades y notificar a titulares afectados si el riesgo es alto, siguiendo `SECURITY.md`.
