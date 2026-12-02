# Arquitectura Frontend — `kronlearn-frontend`

Arquitectura **Feature-Driven** en Angular 20.3 con componentes standalone, Signals, SSR/SSG para rutas públicas y lazy-loading por dominio.

## Capas del Módulo (`kronlearn-app/src/app/`)
- **`core/`**: Autenticación (`AuthService`, `tokenStore`, `AuthGuard`, `AdminGuard`, `ProfileGuard`), interceptors funcionales (`apiPrefixInterceptor`, `authInterceptor`, `errorInterceptor`), almacenamiento SSR-safe (`SafeStorageService`), `GlobalErrorHandler`, estado de sesión (`UserStore`) y shell (`LayoutComponent`, `TopbarComponent`).
- **`design-system/`**: Librería visual reutilizable organizada bajo Atomic Design (`atoms/`, `molecules/`, `organisms/`, `templates/`) + `ThemeService`. Sin dependencias hacia `features/`.
- **`features/`**: Dominios autónomos y lazy-loaded (`landing`, `auth`, `profile`, `cursos`, `entrenamiento`, `evaluation`, `curriculum`, `coaching`, `certificates`, `gamification`, `challenges`, `notifications`, `discusion`, `actividad`, `admin`, `portfolio`, `public-verify`, `settings`).
- **`dashboard/`**: Panel adaptativo del estudiante (`OnPush`) con generador universal de cursos multi-idioma.
- **`shared/`**: Modales transversales, `ToastService` y utilidades puras.

## Convenciones Clave
- **Estado:** Signals (`signal`, `computed`, `input`, `output`) para estado reactivo síncrono; RxJS con `takeUntilDestroyed()` para flujos asíncronos.
- **Renderizado IA Seguro:** `LessonRendererComponent` convierte Markdown, fórmulas (`$$`), callouts (`>`) y tablas en un AST tipado sin `innerHTML`.
- **SEO & Privacidad:** `public/robots.txt` y `public/sitemap.xml` indexan únicamente `/` y `/verify`, excluyendo todas las rutas autenticadas y `/api/`.
