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
