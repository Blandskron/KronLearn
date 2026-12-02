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
| `/cursos/*` (`/courses`) | `AuthGuard` | Rutas de aprendizaje, aula virtual y `LessonRendererComponent` (AST seguro) |
| `/entrenamiento/*` (`/practice`) | `AuthGuard` | Glosario y flashcards SM-2 |
| `/evaluation/*`, `/discusion/*` | `AuthGuard` | Evaluación formativa por rúbricas y foro comunitario |
| `/coaching/*` | `AuthGuard` | Chat con Tutor IA (`/coaching/chats`) y bienestar |
| `/curriculum/*`, `/admin` | `AuthGuard` + `AdminGuard` | Diseño curricular y consola de administración |
| `/gamification/*`, `/challenges/*`, `/notifications/*`, `/certificates/*`, `/settings/privacy` | `AuthGuard` | Módulos transversales y privacidad |

## Proxy Nginx (`kronlearn-app/nginx.conf`)
Mapea `/api/{auth,profile,gamification,levels,activities,notifications,evaluation,curriculum,certificates,coaching,challenges}/` hacia sus respectivos contenedores con resolución DNS dinámica.
