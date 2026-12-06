# AGENTS.md — `kronlearn-gamification-service`

## Responsabilidad del Servicio
Gestiona el ledger de puntos (`points_transactions`), el saldo por usuario (`user_points`), el ranking, los rangos, las insignias (`user_badges`) y las rachas (`user_streaks`, `user_study_days`) de la plataforma. Es la única fuente de rangos e insignias: ningún otro servicio debe calcularlos.

## Restricciones y Convenciones
- **Autorización estricta**:
  - `POST /api/v1/gamification/points/add-internal` valida `X-API-KEY` con `APIKeyValidator` (tiempo constante).
  - `POST /api/v1/gamification/points/add` requiere rol `admin` en el JWT (`403` para usuarios regulares).
- **Privacidad**: `GET /api/v1/gamification/ranking` nunca expone `user_ref`; usa `pseudonymize_ref` con la misma `PII_PSEUDONYM_SALT` que `challenges-service`.
- **Ledger**: todo cambio de saldo pasa por `PointsService.award` (una transacción: bloqueo de fila, saldo y movimiento). Nunca actualizar `user_points` directamente.
- **Idempotencia**: persistente en BD, única por `(issuer_service, user_ref, idempotency_key)`.
- **Contratos**: `add-internal` usa `PointsAwardContract`/`PointsAwardResultContract` de `kronlearn_shared.contracts.gamification`.
- **Esquema**: las tablas se crean solo desde `db/` (Alembic); `app/models` es un espejo.
- **Portabilidad SQL**: Usar `func.now()` en `UserPoints.last_updated` (compatible con PostgreSQL y SQLite).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-gamification-service python -m pytest backend/kronlearn-gamification-service/tests -v`.

## Al modificar el módulo
1. Todo nuevo endpoint de modificación de puntos debe validar rol `admin` o `APIKeyValidator`.

## Criterios de aceptación
1. `/points/add-internal` rechaza peticiones sin `X-API-KEY` (`401`) o con clave inválida (`403`), con cuerpo `ErrorResponse`.
2. Cada movimiento queda en `points_transactions` y la suma del ledger por usuario es igual a `user_points.total_points`.
3. La misma `idempotency_key` de un mismo emisor y usuario se aplica exactamente una vez, también bajo concurrencia real en PostgreSQL (`tests/test_postgres_concurrency.py`) y tras un fallo de base de datos.
4. La respuesta informa `requested_delta` y `applied_delta`; el saldo nunca baja de 0.
5. `/points/add` exige rol `admin`, `target_user_ref`, `reason` y respeta `ADMIN_ADJUSTMENT_LIMIT`; el movimiento guarda `actor_ref`.
6. `/ranking` responde `200` a cualquier usuario autenticado y nunca expone `user_ref`; `/ranking/admin` responde `403` a no administradores.
7. Con `APP_ENV=prod`, la configuración falla al arrancar si faltan `INTERNAL_API_KEYS` o `PII_PSEUDONYM_SALT`, y la documentación OpenAPI no se expone.
8. `/health` y `/ready` responden `200`.

```bash
PYTHONPATH=backend/kronlearn-gamification-service python -m pytest backend/kronlearn-gamification-service/tests -v
# Concurrencia contra PostgreSQL (base desechable):
KRONLEARN_TEST_POSTGRES_URL=postgresql+psycopg://postgres:postgres@localhost:5432/kl_test \
  PYTHONPATH=backend/kronlearn-gamification-service python -m pytest backend/kronlearn-gamification-service/tests/test_postgres_concurrency.py -v
python -m ruff check backend/kronlearn-gamification-service
python -m bandit -r backend/kronlearn-gamification-service -c pyproject.toml -q
```
