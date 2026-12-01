# `deploy/`

Configuraciones y recursos de despliegue para el ecosistema **KronLearn**.

## Archivos
- `docker-compose.yml`: Orquestación local/staging de PostgreSQL 16, los 11 microservicios en `../backend/` y la aplicación web en `../frontend/kronlearn-app`.

## Uso

```bash
# Desde la raíz del repositorio
docker compose -f deploy/docker-compose.yml up --build
```
