# Quality Gates — `kronlearn-auth-service`

1. `GET /health` retorna `200` y rechaza `POST` (`405`); `GET /ready` valida DB y claves RSA (`200`/`503`).
2. No existe ningún superusuario con contraseña fija ni creación silenciosa sin variables `DJANGO_SUPERUSER_*`.
3. Claims RS256 (`sub`, `user_id`, `username`, `email`, `groups`, `token_type`, `iss`) emitidos en `login` y `refresh`.
4. Flujos completos `register` → `login` → `refresh` (rotación + replay `401`) → `me` (`GET`/`PATCH`/`DELETE`) → `me/export` → `logout` (anti-IDOR `403`) → `password/change` → `password/reset` pasan en pruebas automatizadas.

```bash
USE_SQLITE=1 python backend/kronlearn-auth-service/manage.py test accounts -v 2
```
