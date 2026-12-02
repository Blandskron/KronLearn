# Runbook Operativo (`RUNBOOK.md`)

Guía operativa para provisión, diagnóstico, rollback y recuperación del ecosistema **KronLearn**.

---

## 1. Provisión Independiente de Base de Datos (`db/`)
La base de datos `kronlearn_db` (33 tablas) se crea y migra **antes** de iniciar los microservicios:

```bash
# Instalar esquema completo (Alembic head)
PYTHONPATH=db python db/scripts/db_manager.py install

# Verificar estado actual de migraciones
PYTHONPATH=db python db/scripts/db_manager.py status

# Exportar SQL legible (install y rollback)
PYTHONPATH=db python db/scripts/db_manager.py export-sql
# Salidas: db/sql/schema_up.sql y db/sql/schema_down.sql
```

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

## 4. Incidentes Comunes
| Síntoma | Causa probable | Acción de recuperación |
| --- | --- | --- |
| `429` o caída de proveedor LLM remoto | Límite de tasa en Groq/API externa | `LLMGateway` conmuta automáticamente a `ollama` o `deterministic` según `LLM_FALLBACK_CHAIN`. |
| Error `UndefinedTable` al iniciar servicio | BD no migrada previamente | Ejecutar `PYTHONPATH=db python db/scripts/db_manager.py install` o verificar contenedor `db-migrate`. |
| `503` en `/ready` | PostgreSQL inaccesible | Verificar `DATABASE_URL` y estado del servicio `postgres`. |


---

## 5. Protocolo de Respuesta a Incidentes y Brechas de Privacidad (72h)
Conforme a **GDPR Art. 33–34** y **Ley N° 21.719** (Agencia de Protección de Datos Personales):
1. **Detección y Contención (0–4h)**: Identificar alcance vía `X-Trace-ID` y `privacy_audit_logs`; revocar claves comprometidas (`INTERNAL_API_KEYS`, rotación de `JWT_PRIVATE_KEY` y `PII_ENCRYPTION_KEY`) con aprobación humana.
2. **Evaluación de Riesgo (4–24h)**: Determinar categorías de PII afectadas, volumen de titulares y si los datos estaban cifrados (`FieldEncryptor`) o seudonimizados (`pseudonymize_ref`).
3. **Notificación Regulatoria y a Titulares (≤ 72h)**: Reportar a la autoridad competente cuando exista riesgo para derechos/libertades y notificar a titulares afectados si el riesgo es alto, siguiendo `SECURITY.md`.
