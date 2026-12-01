# Documentación Técnica — `kronlearn-frontend`

## Rutas Principales (`kronlearn-app/src/app/app.routes.ts`)

| Ruta | Guard | Feature |
|---|---|---|
| `/login`, `/register` | Pública | Autenticación |
| `/dashboard` | `AuthGuard` | Panel unificado del estudiante |
| `/profile` (`init`, `detect`, `finalize`) | `AuthGuard` | Diagnóstico cognitivo y selección libre de tema |
| `/cursos` | `AuthGuard` | Rutas de aprendizaje, niveles y evaluaciones |
| `/entrenamiento` | `AuthGuard` | Glosario contextual por tema |
| `/evaluacion` | `AuthGuard` | Evaluación adaptativa por rúbricas |
| `/curriculo` | `AuthGuard` + `AdminGuard` | Diseño y revisión curricular |
| `/acompanamiento` | `AuthGuard` | Acompañamiento conversacional y bienestar |
| `/discusion`, `/actividad`, `/challenges`, `/gamification`, `/notifications`, `/certificates` | `AuthGuard` | Módulos transversales |

## Proxy Nginx (`kronlearn-app/nginx.conf`)
Mapea `/api/{auth,profile,gamification,levels,activities,notifications,evaluation,curriculum,certificates,coaching,challenges}/` hacia sus respectivos contenedores.
