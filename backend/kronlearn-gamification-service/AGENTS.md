# AGENTS.md — `kronlearn-gamification-service`

## Responsabilidad del Servicio
Gestiona el saldo de puntos por usuario (`user_points`) y el ranking de la plataforma.

## Restricciones y Convenciones
- **Autorización estricta**:
  - `POST /api/v1/gamification/points/add-internal` valida `X-API-KEY` con `APIKeyValidator` (tiempo constante).
  - `POST /api/v1/gamification/points/add` requiere rol `admin` en el JWT (`403` para usuarios regulares).
- **Portabilidad SQL**: Usar `func.now()` en `UserPoints.last_updated` (compatible con PostgreSQL y SQLite).

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con `PYTHONPATH=backend/kronlearn-gamification-service python -m pytest backend/kronlearn-gamification-service/tests -v`.
