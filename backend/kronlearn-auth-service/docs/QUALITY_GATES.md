# Quality Gates — `kronlearn-auth-service`

1. `/health` retorna `200`.
2. No existe ningún superusuario con contraseña fija tras `migrate`.
3. Flujo completo `register` -> `login` -> `me` pasa en pruebas automatizadas.

```bash
USE_SQLITE=1 python backend/kronlearn-auth-service/manage.py test accounts -v 2
```
