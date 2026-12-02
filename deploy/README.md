# `deploy/`

Configuraciones y recursos de despliegue para el ecosistema **KronLearn**.

## Archivos
- `docker-compose.yml`: Orquestación local/staging de PostgreSQL 16, los 11 microservicios en `../backend/` y la aplicación web en `../frontend/kronlearn-app`.

## Uso (1 Comando Docker)

```bash
# Desde la raíz del repositorio (construye, migra BD y crea superusuario admin_kron)
docker compose --env-file .env -f deploy/docker-compose.yml up --build -d
```

- **Frontend:** `http://localhost:4200`
- **PostgreSQL (host):** `localhost:5433` por defecto (`POSTGRES_HOST_PORT:-5433`) para evitar colisiones con instancias locales en `5432`.
- **Superusuario:** `admin_kron` (grupo `admin`), configurable con `KRONLEARN_ADMIN_USER`, `KRONLEARN_ADMIN_EMAIL` y `KRONLEARN_ADMIN_PASSWORD`.
