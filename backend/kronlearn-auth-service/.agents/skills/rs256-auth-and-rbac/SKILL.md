---
name: rs256-auth-and-rbac
description: Cómo gestionar autenticación RS256, rotación de refresh tokens, grupos RBAC y señales post_migrate en kronlearn-auth-service.
---

# Autenticación RS256 y RBAC en `kronlearn-auth-service`

## Procedimiento
1. Todo cambio de claims en el JWT debe mantener `user_id` / `sub` y `groups`.
2. Nunca introducir contraseñas por defecto en `accounts/signals.py`.
3. Validar con:
   ```bash
   USE_SQLITE=1 python backend/kronlearn-auth-service/manage.py test accounts -v 2
   ```
