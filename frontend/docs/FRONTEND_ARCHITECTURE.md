# Arquitectura Frontend (`FRONTEND_ARCHITECTURE.md`)

- **Framework**: Angular `20.3.0` (Standalone Components, SSR/SPA, TypeScript `strict: true`, `strictTemplates: true`).
- **Estado Reactivo**: Angular Signals (`signal`, `computed`) + RxJS para flujos HTTP asíncronos.
- **Detección de Cambios**: `ChangeDetectionStrategy.OnPush` en todos los componentes nuevos/evolucionados.
- **Enrutamiento**: Lazy loading por dominio (`dashboard`, `profile`, `coaching`, `cursos`, `evaluation`, `certificates`, `verify` público, `settings/privacy`, `curriculum` admin).
- **Seguridad**: Sin JWT ni PII en `localStorage`; sesión vía memoria + cookies `HttpOnly` (`withCredentials: true`), sin scripts externos (`lucide-angular` embebido) y cabeceras CSP/OWASP en [nginx.conf](../kronlearn-app/nginx.conf).
