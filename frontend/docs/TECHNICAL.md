# Documentación Técnica — `kronlearn-frontend`

## Stack Verificado
- **Framework:** Angular `20.3.x` (standalone components, Signals, SSR/SSG prerendering, lazy-loading).
- **Testing & Lint:** Vitest (`@angular/build:unit-test`), ESLint 9 + `angular-eslint`, TypeScript `~5.9.2`.
- **Contenedor:** Multi-stage `node:22-alpine` → `nginx:stable-alpine` con `absolute_redirect off;`, `resolver 127.0.0.11` y CSP con soporte para Google Fonts sin `onload=` inline.

## Rutas Principales (`kronlearn-app/src/app/app.routes.ts`)

| Ruta | Guard | Feature |
|---|---|---|
| `/`, `/verify`, `/u/:handle` | Pública | Landing Page (Kroni SVG, FAQ, Transparencia IA), verificación de certificados y portafolio |
| `/login`, `/register`, `/forgot-password`, `/reset-password`, `/auth/callback` | Pública (lazy) | Acceso, registro (`prompt=create`) y recuperación de marca propia en 1 clic (PKCE `S256`, sin marca de proveedor externo; cierre de sesión hacia `/`) |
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
Mapea `/api/{profile,gamification,levels,activities,notifications,evaluation,curriculum,certificates,coaching,challenges}/` hacia sus respectivos contenedores con resolución DNS dinámica y sirve `/kroniam-config.json` (generado al arranque por `docker-entrypoint.d/40-kroniam-config.sh`) con `Cache-Control: no-store`.

Arquitectura **Feature-Driven** en Angular 20.3 con componentes standalone, Signals, SSR/SSG para rutas públicas y lazy-loading por dominio.

## Arquitectura: capas del módulo (`kronlearn-app/src/app/`)
- **`core/`**: Autenticación KronIAM OIDC + PKCE (`KroniamService`, `AuthService`, `tokenStore`, `AuthGuard`, `AdminGuard`, `AuthorGuard`, `ProfileGuard`), interceptors funcionales (`apiPrefixInterceptor`, `authInterceptor`, `errorInterceptor`), almacenamiento SSR-safe (`SafeStorageService`), `GlobalErrorHandler`, estado de sesión (`UserStore`) y shell (`LayoutComponent`, `TopbarComponent`).
- **`design-system/`**: Librería visual reutilizable organizada bajo Atomic Design (`atoms/`, `molecules/`, `organisms/`, `templates/`) + `ThemeService`. Sin dependencias hacia `features/`.

## Design system "Playful" (marca inspirada en apps de idiomas)
- **Tokens en tres niveles** (`src/styles/tokens/`): `tokens.dtcg.json` (fuente DTCG) → `primitives.css` (paleta verde de marca `#58CC02`, azul `#1CB0F6`, amarillo XP, naranja racha, rojo, púrpura IA y neutrales claro/tinta) → `semantic.css` (tema claro por defecto, oscuro con `[data-theme="dark"]`; todo par texto/fondo ≥ 4.5:1 WCAG 2.2 AA) → `component.css` (botón, campo, tarjeta, progreso, shell). Las features usan solo tokens semánticos.
- **Temas (`ThemeService`)**: inicializado al arranque en `app.config.ts` mediante `provideAppInitializer`, persistido en `SafeStorageService` (`kronlearn.theme`) y sincronizado con `prefers-color-scheme`.
- **Lenguaje visual e identidad SVG (`public/assets/`)**: tipografía Nunito, esquinas amplias (`--radius-md` 14 px, `--radius-lg` 20 px), tarjetas planas con borde de 2 px (base de 5 px si son interactivas), botones táctiles 3D (color sólido + "labio" de 4 px que se hunde al pulsar), barras de progreso de 16 px con brillo y mascota Kroni (`mascot/kroni-{welcome,thinking,celebrating}.svg`, ilustraciones e íconos SVG sin `<script>`, `<foreignObject>`, handlers `on*` ni `bypassSecurityTrustHtml`).
- **Botones**: `<kl-button variant="primary|secondary|info|ai|danger|ghost" size="sm|md|lg" [block]>` o las clases globales `.btn .btn-primary|.btn-secondary|.btn-info|.btn-danger|.btn-ghost` con `.btn-sm|.btn-lg|.btn-block`. En el tema oscuro el texto sobre acentos es tinta (`--text-on-accent`), nunca blanco.
- **Componentes**: `kl-badge` (tonos `indigo|cyan`→azul, `violet`→IA, `emerald`→verde, `gold`→amarillo, `energy`→naranja, `danger`), `kl-bento-card`, `kl-progress-tracker` (`tone`), `kl-state-view` (con Kroni), `kl-learning-path` (ruta en zigzag con nodos circulares), `kl-stat-pill` (racha, XP, gemas, vidas) y `kl-mascot-bubble` (Kroni con globo de diálogo).
- **Shell**: barra lateral con etiquetas en escritorio (> 1024 px), barra superior con XP, campana y usuario, y en ≤ 1024 px menú lateral deslizable más pestañas inferiores (Inicio, Cursos, Práctica, Progreso, Tutor). Los enlaces usan `routerLinkActive` y `aria-current="page"`.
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
