# AGENTS.md — `kronlearn-frontend`

## Rol del Componente
Interfaz de usuario unificada de **KronLearn** construida con Angular 20 (standalone components, Signals, SSR).

## Restricciones y Convenciones
- **Cero secretos en cliente**: Prohibido almacenar API keys internas en `environment*.ts` o enviar `x-api-key` desde el navegador.
- **Transparencia IA**: No exponer cantidad de agentes, nombres internos ni topología del motor adaptativo en textos, rutas o componentes.
- **Autenticación y Sesión de Marca Propia (`first_party = true`, OIDC + PKCE `S256`)**:
  - Ninguna pantalla visible al usuario (`/login`, `/register`, `/forgot-password`, `/reset-password`, `/auth/callback`, `/settings/privacy`) debe mencionar KronIAM, OIDC ni PKCE: la experiencia de acceso y registro (`prompt=create`) opera como marca propia de KronLearn en 1 clic (con protección anti-bucle `?reason=expired` / `?manual=1`) y el cierre de sesión retorna a `/`.
  - Los tokens (`accessToken` opaco, `idToken` y `refreshToken` rotativo) viven solo en memoria (`tokenStore()`). Nunca guardar tokens ni datos personales en `localStorage` (solo preferencias como el tema, vía `SafeStorageService`).
  - `KroniamService` descubre endpoints desde `<issuer>/.well-known/openid-configuration`, valida `state`, `iss` (RFC 9207) y `nonce` en `/auth/callback`, y restaura la sesión tras F5 mediante `prompt=none` cuando la pestaña tenía sesión activa.
  - `UserStore` se hidrata con los claims (`sub`, `name`, `email`, `organization`, `roles`) del `id_token`; toda autorización real la valida cada microservicio por introspección RFC 7662. Toda redirección de sesión inválida apunta a `/login`.
- **Prohibido simular métricas**: No usar `Math.random()` para puntuaciones, coincidencias o tiempos de estudio.

## Protocolo de Trabajo
1. Consultar `docs/TECHNICAL.md`.
2. Validar con los comandos de Criterios de aceptación (typecheck, vitest y build) y, si cambia un recorrido, con Playwright: `npm --prefix frontend/kronlearn-app run e2e` (mocks en `e2e/support/mock-platform.ts`).

## Al modificar el módulo
1. Todo cliente HTTP (`*.api.ts`) debe leer el token mediante `tokenStore().accessToken()` o delegar en `authInterceptor`, usando `ENV_SERVICES`.
2. Las rutas internas protegidas usan `AuthGuard`; `AdminGuard` para administración y `AuthorGuard` para la autoría del catálogo (instructores y administradores).
3. Estados de carga, error y vacío con `kl-state-view`; formularios y diálogos accesibles con teclado (el e2e corre axe en tema claro y oscuro).

## Criterios de aceptación
1. **Typecheck estricto:** `npm --prefix frontend/kronlearn-app run typecheck` (`exit 0`).
2. **Pruebas unitarias (Vitest):** `npm --prefix frontend/kronlearn-app exec ng -- test --watch=false` (`100%` en verde).
3. **Compilación Producción + SSR:** `npm --prefix frontend/kronlearn-app run build` (`exit 0`, `0` errores SSR).
4. **Seguridad y Gobernanza:**
   - Cero secretos o API keys en `environment*.ts`.
   - Cero `innerHTML` en renderizado de contenido IA (`LessonRendererComponent` usa AST tipado).
   - Validación MIME `application/pdf` antes de previsualizar certificados.
   - `npx --yes kronforge validate .` en estado `PASS` (`0` errores, `0` advertencias).

```bash
npm --prefix frontend/kronlearn-app run typecheck
npm --prefix frontend/kronlearn-app exec ng -- test --watch=false
npm --prefix frontend/kronlearn-app run build
npx --yes kronforge validate .
```
