# AGENTS.md — `kronlearn-auth-service`

## Responsabilidad del Servicio
Emite y rota tokens JWT asimétricos RS256, gestiona registro, login/logout (cookies `HttpOnly` + JSON), blacklist de refresh tokens y roles (`admin`, `user`).

## Restricciones y Convenciones
- **Cero credenciales hardcodeadas**: El signal `post_migrate` en `accounts/signals.py` solo crea superusuario si las variables `DJANGO_SUPERUSER_*` están definidas.
- **Claves asimétricas**: Solo este servicio posee la clave privada RSA; los demás microservicios solo leen la clave pública.
- **Cookies seguras**: `LoginView` lee `AUTH_COOKIE_SECURE` desde `settings.SIMPLE_JWT`.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar siempre con `USE_SQLITE=1 python backend/kronlearn-auth-service/manage.py test accounts -v 2`.
