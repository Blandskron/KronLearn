---
name: universal-frontend-features
description: Cómo añadir vistas, rutas y clientes API en kronlearn-frontend manteniendo transparencia IA, seguridad de tokens y compatibilidad SSR.
---

# Desarrollo de Features en `kronlearn-frontend`

## Procedimiento
1. Todo cliente HTTP (`*.api.ts`) debe leer el token mediante `tokenStore().accessToken()` o delegar en `authInterceptor`, usando `ENV_SERVICES`.
2. Las rutas internas protegidas usan `AuthGuard` (y `AdminGuard` si requieren rol `admin`).
3. Verifica siempre que la compilación SSR + Browser pase:
   ```bash
   cd frontend/kronlearn-app && npm run build
   ```
