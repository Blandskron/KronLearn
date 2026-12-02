# FRONTEND_AUDIT — Auditoría Integral y Línea Base de KronLearn Frontend

> **Fecha:** 2026-12-02 · **Fase:** Ciclo 0 (Solo Auditoría, Arquitectura y Planificación — sin refactorización masiva ni cambios de contratos backend).  
> **Inventario completo:** [`FRONTEND_FILE_INVENTORY.md`](FRONTEND_FILE_INVENTORY.md) (**255** archivos propios inspeccionados, **0** omitidos).

---

## 1. Resumen Ejecutivo y Estado Real

El frontend de KronLearn (`frontend/kronlearn-app`) es una SPA/SSR construida con **Angular 20.3.0** (`@angular/build`, standalone components, Signals parciales) que ya compila (`npm run build` exitoso, bundle inicial `477.73 kB` raw / `132.09 kB` transfer) e integra 11 microservicios vía Nginx (`/api/<servicio>/`).

Sin embargo, la auditoría archivo por archivo demuestra que conviven **dos generaciones de código** dentro del mismo repositorio:
- Una capa reciente moderna (`landing.page.ts`, `lesson-renderer.component.ts`, `design-system/`, `privacy-settings.page.ts`) con Signals, `OnPush`, `@for`/`@if` y tokens CSS.
- Una base heredada extensa (`dashboard/`, `features/cursos/`, `features/auth/`, `features/profile/`, `features/challenges/`, `features/coaching/`) con hojas CSS monolíticas (`dashboard.page.css`: 2,330 líneas), `*ngIf`/`*ngFor` (37 de 43 templates), colores hex hardcodeados (40 de 45 CSS), 63 archivos dependientes de emojis Unicode, 24 archivos con `.subscribe()` sin limpieza y acceso directo a `localStorage` en 20 archivos (provocando `ReferenceError: localStorage is not defined` durante el prerendering SSR).

---

## 2. Línea Base de Versiones y Matriz de Compatibilidad

| Tecnología | Versión Actual en Repo | Última Estable Verificada (`angular.dev` / npm) | Estado / Riesgo |
|---|---|---|---|
| **Angular Core / CLI / Build** | `^20.3.0` / `^20.3.1` | `21.x` / `22.x` (y parches `20.3.35+`) | **P0 Seguridad**: `npm audit` reporta vulnerabilidades `critical` en `@angular/ssr` (`<=20.3.35`) y `high` en `@angular/core`, `common`, `compiler`, `forms`, `router`, `platform-browser`, `platform-server`. |
| **Angular CDK** | `^20.2.10` | `20.3.x` / `21.x` / `22.x` | Desalineada con `@angular/core` (`20.3.0`) y subutilizada (sin Dialog/Overlay/A11y traps). |
| **TypeScript** | `~5.9.2` | `5.9.x` (Angular 20/21) · `6.0.x` (Angular 22) | Compatible con Angular 20.3 y 21.x. |
| **RxJS** | `~7.8.0` | `7.8.x` | Vigente y compatible con Angular 20/21/22. |
| **Zone.js** | `^0.15.1` | Opcional (Zoneless estable en Angular 20.2+/21+) | Aún acoplado a `zone.js` en `angular.json:17`. |
| **Node.js** | Host `v24.15.0` · Dockerfile `node:20-alpine` | `^20.19.0`, `^22.12.0+`, `^24.x` | Desalineación entre entorno Docker (`node:20-alpine`) y host (`v24.15.0`). |
| **Testing** | Karma `~6.4.0` + Jasmine `~5.9.0` | `@angular/build:unit-test` (Vitest) + Playwright | Karma deprecado; `playwright.config.ts` existe pero `@playwright/test` no está en `devDependencies`. |
| **Linting** | Ninguno (`eslint` ausente) | ESLint 9 flat config + `angular-eslint` | **Brecha crítica**: sin control estático de templates ni a11y en CI. |
| **KronForge CLI** | `3.5.0` | `3.5.0` (`PASS`, 0 errores, 0 advertencias) | Cumplimiento documental activo. |

---

## 3. Hallazgos Cuantificados (Evidencia de 255 Archivos)

| Dimensión | Métrica Observada | Evidencia Concreta | Severidad |
|---|---|---|---|
| **Seguridad (Dependencias)** | **55 vulnerabilidades** (`5 critical`, `37 high`, `12 moderate`, `1 low`) | `npm audit`: `@angular/ssr`, `cross-spawn`, `piscina`, `proxy-addr`, `tar`, `@angular/*` | `P0` |
| **Despliegue / SSR / SEO** | `Dockerfile` sobrescribe `index.html` con `login/index.html` | `frontend/kronlearn-app/Dockerfile` (`cp dist/kronlearn/browser/login/index.html dist/kronlearn/browser/index.html`) | `P0` |
| **Seguridad (Sanitización)** | 1 uso de `bypassSecurityTrustResourceUrl` sin validar MIME del blob | `src/app/features/certificates/preview/preview.page.ts:67` | `P0` |
| **SSR / Estabilidad** | `ReferenceError: localStorage is not defined` en prerender | 20 archivos acceden directo a `localStorage`/`sessionStorage` (ej. `cursos.api.ts:83`, `dashboard.page.ts:74`) | `P0` |
| **Memory Leaks / RxJS** | 24 archivos con `.subscribe()` sin `takeUntilDestroyed` / `ngOnDestroy` | Ej. `my-challenges.page.ts` (5 subs), `inbox.page.ts` (3 subs), `generate-level.page.ts` (3 subs) | `P1` |
| **TypeScript Estricto** | 44 ocurrencias de `any` en 23 archivos; faltan flags estrictos | `curriculum.api.ts` (6), `chats.page.ts` (4), `evaluate.page.ts` (4); `tsconfig.json` sin `noUncheckedIndexedAccess` | `P1` |
| **Rendimiento / Change Detection** | Solo **22 / 63** componentes (`34.9%`) usan `OnPush`; `0` `@defer` | `dashboard.page.ts` (470 líneas, `Chart.js` en chunk `273.83 kB`), `admin-console.page.ts` (355 líneas) | `P1` |
| **Design System / Temas** | **40 / 45** CSS con hex hardcodeados; **23** CSS con `0` `var(--*)` | `dashboard.page.css` (2,330 líneas, 44.4 KB), `mis-certificaciones.page.css` (633 líneas) | `P1` |
| **Identidad Gráfica** | **63** archivos usan emojis Unicode; `0` biblioteca SVG propia | Sin carpeta `public/assets/icons/` ni `illustrations/` ni mascota vectorial | `P1` |
| **Modernización Templates** | **37 / 43** HTML (`86%`) aún usan `*ngIf` / `*ngFor` / `*ngSwitch` | Mezcla inconsistente de sintaxis heredada y `@if`/`@for` | `P2` |
| **Accesibilidad (WCAG 2.2 AA)** | 24 HTML con `<button>` sin `type`; 2 con `(click)` en `<div>` | `topbar.component.html:90`, `feedback-modal.component.html:1-2` | `P1` |
| **Testing** | Solo **9** archivos `.spec.ts` para **125** archivos fuente (`7.2%`) | Cobertura nula en flujos críticos (login, profile/init, cursos, evaluación, dashboard) | `P1` |
| **Higiene del Repositorio** | 3 archivos residuales/huérfanos | `frontend/kronlearn-app/._dist`, `frontend/kronlearn-app/._node_modules`, `frontend/package-lock.json` | `P1` |

---

## 4. Mapa de Rutas Actual (`src/app/app.routes.ts`)

- **Públicas:** `/` (`LandingPage`, lazy), `/login` (`LoginPage`, **eager** — migrar a lazy), `/register` (`RegisterPage`, **eager** — migrar a lazy), `/verify` (`PublicVerifyPage`, lazy), `/u/:handle` (`PublicPortfolioPage`, lazy), más `...AUTH_ROUTES` (solapamiento a limpiar).
- **Autenticadas (`AuthGuard`, bajo `LayoutComponent`):** `/dashboard`, `/mis-certificaciones`, `/profile/*`, `/coaching/*`, `/cursos/*` (alias `/courses`), `/entrenamiento/*` (alias `/practice`), `/discusion/*`, `/evaluation/*`, `/actividad/*`, `/gamification/*`, `/challenges/*`, `/notifications/*`, `/certificates/*`, `/settings/privacy`.
- **Administración (`AuthGuard` + `AdminGuard`):** `/curriculum/*`, `/admin`.
- **Errores:** `/forbidden`, `/not-found`, `**` (`NotFoundPage`).

> **Inconsistencia detectada:** Mezcla de rutas en español e inglés (`cursos`/`courses`, `entrenamiento`/`practice`, `mis-certificaciones`/`certificates`, `discusion`, `actividad`) que debe estandarizarse preservando redirecciones de compatibilidad.

---

## 5. Dependencias y Contratos con el Backend

La auditoría confirma las siguientes necesidades futuras que requieren coordinación con backend (sin modificar contratos en esta fase):
1. **Recuperación de contraseña** (`/forgot-password`, `/reset-password`): requiere endpoints en `kronlearn-auth-service`.
2. **Progreso real de generación IA (SSE / polling de estado)**: `curriculum` y `evaluation` hoy responden síncronamente o con estado binario; para evitar barras de progreso falsas se requieren eventos de etapa real (`queued`, `structuring`, `generating_lessons`, `ready`).
3. **Cookies `HttpOnly` + `SameSite` end-to-end**: hoy el frontend persiste `access_token` en `localStorage` (`token.store.ts`) además de cookies; migrar a sesión basada exclusivamente en cookies `HttpOnly` + protección CSRF requiere alinear los 11 microservicios y el gateway Nginx.
4. **Unificación de contratos `cursos` ↔ `levels`**: `cursos.api.ts` conserva rutas legadas (`/certificaciones`, `/niveles/{id}/preguntas`, `/niveles/evaluar`) mientras `levels` expone `/levels/me`, `/levels/{id}/questions`, `/levels/evaluate`.

---

## 6. Bloqueos y Limitaciones Registradas en Fase 0

- **Pruebas unitarias (`ng test`)**: No se ejecutó Karma/Chrome headless en esta fase por requerir binario Chrome configurado en CI y porque la migración planificada es a Vitest (`@angular/build:unit-test`).
- **Playwright E2E**: `@playwright/test` no está instalado en `package.json` (`devDependencies`), por lo que `e2e/smoke.spec.ts` no puede ejecutarse hasta instalar la dependencia en Ciclo 1/8.
- **Lighthouse de campo (CrUX p75)**: No existen datos de campo en producción aún; en `PERFORMANCE.md` se diferencia explícitamente la línea base de laboratorio vs. métricas de campo futuras.
