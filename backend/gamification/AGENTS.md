# AGENTS.md — `gamification`

## Responsabilidad del Servicio
Gestiona el ledger de puntos (`points_transactions`), el saldo por usuario (`user_points`), el ranking, los rangos, las insignias (`user_badges`) y las rachas (`user_streaks`, `user_study_days`) de la plataforma. Es la única fuente de rangos e insignias: ningún otro servicio debe calcularlos.

## Restricciones y Convenciones
- **Autorización estricta**:
  - `POST /api/v1/gamification/points/add-internal` valida cuentas de servicio KronIAM (`subject_type` `service`/`agent`, rol `service.<nombre>`) o `X-API-KEY` con `verify_internal_caller`.
  - `POST /api/v1/gamification/points/add` requiere rol `admin` validado vía KronIAM (`403` para usuarios regulares).
- **Privacidad**: `GET /api/v1/gamification/ranking` nunca expone `user_ref`; usa `pseudonymize_ref` con la misma `PII_PSEUDONYM_SALT` que `challenges-service`.
- **Ledger**: todo cambio de saldo pasa por `PointsService.award` (una transacción: bloqueo de fila, saldo y movimiento). Nunca actualizar `user_points` directamente.
- **Idempotencia**: persistente en BD, única por `(issuer_service, user_ref, idempotency_key)`.
- **Contratos**: `add-internal` usa `PointsAwardContract`/`PointsAwardResultContract` de `kronlearn_shared.contracts.gamification`.
- **Esquema**: las tablas se crean solo desde `db/` (Alembic); `app/models` es un espejo.
- **Portabilidad SQL**: Usar `func.now()` en `UserPoints.last_updated` (compatible con PostgreSQL y SQLite).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH="backend/gamification;backend/shared;db" python -m pytest backend/gamification/tests -v`.

## Al modificar el módulo
1. Todo nuevo endpoint de modificación de puntos debe validar rol `admin` o `require_internal_issuer` (`create_internal_service_dependency`).

## Criterios de aceptación
1. `/points/add-internal` rechaza peticiones sin Bearer de servicio ni `X-API-KEY` (`401`), tokens humanos (`401`) o claves inválidas (`403`), con cuerpo `ErrorResponse`.
2. Cada movimiento queda en `points_transactions` y la suma del ledger por usuario es igual a `user_points.total_points`.
3. La misma `idempotency_key` de un mismo emisor y usuario se aplica exactamente una vez, también bajo concurrencia real en PostgreSQL (`tests/test_postgres_concurrency.py`) y tras un fallo de base de datos.
4. La respuesta informa `requested_delta` y `applied_delta`; el saldo nunca baja de 0.
5. `/points/add` exige rol `admin`, `target_user_ref`, `reason` y respeta `ADMIN_ADJUSTMENT_LIMIT`; el movimiento guarda `actor_ref`.
6. `/ranking` responde `200` a cualquier usuario autenticado y nunca expone `user_ref`; `/ranking/admin` responde `403` a no administradores.
7. Con `APP_ENV=prod`, la configuración falla al arrancar si faltan `PII_PSEUDONYM_SALT` o credenciales inter-servicio (cuenta de servicio KronIAM o `INTERNAL_API_KEYS`), y la documentación OpenAPI no se expone.
8. `/health` y `/ready` responden `200`.

```bash
PYTHONPATH="backend/gamification;backend/shared;db" python -m pytest backend/gamification/tests -v
# Concurrencia contra PostgreSQL (base desechable):
KRONLEARN_TEST_POSTGRES_URL=postgresql+psycopg://postgres:postgres@localhost:5432/kl_test \
  PYTHONPATH="backend/gamification;backend/shared;db" python -m pytest backend/gamification/tests/test_postgres_concurrency.py -v
python -m ruff check backend/gamification
python -m bandit -r backend/gamification -c pyproject.toml -q
```
