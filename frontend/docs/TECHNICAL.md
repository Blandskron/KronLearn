# Documentación Técnica — `kronlearn-frontend`

## Stack Verificado
- **Framework:** Angular `20.3.x` (standalone components, Signals, SSR/SSG prerendering, lazy-loading).
- **Testing & Lint:** Vitest (`@angular/build:unit-test`), ESLint 9 + `angular-eslint`, TypeScript `~5.9.2`.
- **Contenedor:** Multi-stage `node:22-alpine` → `nginx:stable-alpine` con `absolute_redirect off;`, `resolver 127.0.0.11` y CSP con soporte para Google Fonts sin `onload=` inline.

## Rutas Principales (`kronlearn-app/src/app/app.routes.ts`)

| Ruta | Guard | Feature |
|---|---|---|
| `/`, `/verify`, `/u/:handle` | Pública | Landing Page (Kroni SVG, FAQ, Transparencia IA), verificación de certificados y portafolio |
| `/login`, `/register` | Pública (lazy) | Autenticación con `KlAuthLayoutComponent` |
| `/dashboard` | `AuthGuard` | Panel adaptativo del estudiante y generador de cursos multi-idioma |
| `/profile/{init,detect,finalize}` | `AuthGuard` | Onboarding, idioma del curso, diagnóstico y resumen cognitivo |
| `/cursos/list`, `/cursos/catalogo` | `AuthGuard` | Mis cursos y catálogo de instructores (inscripción) |
| `/cursos/:id/workspace`, `/cursos/niveles/:id/preguntas` | `AuthGuard` | Aula del curso (lecciones, bloqueos con motivo, cierre) y cuestionario accesible con resultado en diálogo |
| `/mis-certificaciones` | `AuthGuard` | Cursos completados, revisión del instructor y diplomas |
| `/entrenamiento/*` (`/practice`) | `AuthGuard` | Glosario y flashcards SM-2 |
| `/evaluation/*`, `/discusion/*` | `AuthGuard` | Evaluación formativa por rúbricas y foro comunitario |
| `/coaching/*` | `AuthGuard` | Chat con Tutor IA (`/coaching/chats`) y bienestar |
| `/curriculum/*`, `/admin` | `AuthGuard` + `AdminGuard` | Diseño curricular y consola de administración |
| `/autoria`, `/autoria/:id`, `/autoria/revisiones` | `AuthGuard` + `AuthorGuard` | Estudio de autoría del catálogo (lecciones, clave elegida, vista previa) y revisión de certificados |
| `/notifications/inbox` | `AuthGuard` | Bandeja de avisos: pestañas "Todas" y "No leídas", grupos por día, "Cargar más" (`/notifications/mark-all` redirige aquí) |
| `/gamification/*`, `/challenges/*`, `/certificates/*`, `/settings/privacy` | `AuthGuard` | Módulos transversales y privacidad |

## Proxy Nginx (`kronlearn-app/nginx.conf`)
Mapea `/api/{auth,profile,gamification,levels,activities,notifications,evaluation,curriculum,certificates,coaching,challenges}/` hacia sus respectivos contenedores con resolución DNS dinámica.

Arquitectura **Feature-Driven** en Angular 20.3 con componentes standalone, Signals, SSR/SSG para rutas públicas y lazy-loading por dominio.

## Arquitectura: capas del módulo (`kronlearn-app/src/app/`)
- **`core/`**: Autenticación (`AuthService`, `tokenStore`, `AuthGuard`, `AdminGuard`, `AuthorGuard`, `ProfileGuard`), interceptors funcionales (`apiPrefixInterceptor`, `authInterceptor`, `errorInterceptor`), almacenamiento SSR-safe (`SafeStorageService`), `GlobalErrorHandler`, estado de sesión (`UserStore`) y shell (`LayoutComponent`, `TopbarComponent`).
- **`design-system/`**: Librería visual reutilizable organizada bajo Atomic Design (`atoms/`, `molecules/`, `organisms/`, `templates/`) + `ThemeService`. Sin dependencias hacia `features/`.
- **`features/`**: Dominios autónomos y lazy-loaded (`landing`, `auth`, `profile`, `cursos`, `entrenamiento`, `evaluation`, `curriculum`, `coaching`, `certificates`, `gamification`, `challenges`, `notifications`, `discusion`, `actividad`, `admin`, `autoria`, `mis-certificaciones`, `portfolio`, `public-verify`, `settings`).
- **`dashboard/`**: Panel adaptativo del estudiante (`OnPush`) con generador universal de cursos multi-idioma.
- **`shared/`**: Modales transversales, `ToastService` y utilidades puras.

## Convenciones clave
- **Estado:** Signals (`signal`, `computed`, `input`, `output`) para estado reactivo síncrono; RxJS con `takeUntilDestroyed()` para flujos asíncronos.
- **Renderizado IA Seguro:** `LessonRendererComponent` convierte Markdown, fórmulas (`$$`), callouts (`>`) y tablas en un AST tipado sin `innerHTML`.
- **Notificaciones:** `NotificationsStore` (raíz) lleva el conteo de no leídas desde `GET /me/unread-count`, lo consulta cada 60 s solo con la pestaña visible y al volver a ella, y marca leído de forma optimista con reversión. La campana del topbar abre `NotificationsPanelComponent` (diálogo con `cdkTrapFocus`, foco devuelto a la campana, "99+"); el destino de cada tipo sale de `presentation.ts`, nunca del payload (retos → `/challenges/me`, rango y racha → `/gamification/points`, revisión pendiente → `/autoria/revisiones`, decisión del instructor → `/mis-certificaciones`). Los tipos reflejan `kronlearn_shared.contracts.notifications`.
- **SEO & Privacidad:** `public/robots.txt` y `public/sitemap.xml` indexan únicamente `/` y `/verify`, excluyendo todas las rutas autenticadas y `/api/`.

## Pruebas
- Unitarias (Vitest): `npm --prefix frontend/kronlearn-app run test:ci`.
- E2E (Playwright, con la API simulada en `e2e/support/mock-platform.ts`): `npm --prefix frontend/kronlearn-app run e2e`. Incluyen recorridos con teclado y axe en tema claro y oscuro.
