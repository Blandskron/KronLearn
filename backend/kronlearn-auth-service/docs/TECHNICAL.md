# Documentación Técnica — `kronlearn-auth-service`

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| `GET` | `/health` | Pública | Estado del servicio |
| `POST` | `/auth/register/` | Pública | Crea usuario, asigna grupo `user` y dispara notificación de bienvenida |
| `POST` | `/auth/login/` | Pública | Emite `access_token` y `refresh_token` (JSON + cookies `HttpOnly`) |
| `POST` | `/auth/logout/` | JWT | Agrega `refresh_token` a blacklist |
| `GET` | `/auth/me/` | JWT | Retorna `{id, username, email, is_active, groups}` |
| `POST` | `/auth/refresh/` | Pública | Rota `refresh_token` |
| `GET` | `/docs/schema/`, `/docs/swagger/`, `/docs/redoc/` | Pública | Documentación OpenAPI |
