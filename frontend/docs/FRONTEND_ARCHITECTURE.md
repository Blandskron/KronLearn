# FRONTEND_ARCHITECTURE — Arquitectura Angular Feature-Driven de KronLearn

> **Versión objetivo:** Angular 21+ (migración controlada desde 20.3.x) · **Paradigma:** Feature-Driven + Vertical Slices pragmáticos + Signals-First + Zoneless.

---

## 1. Principios Arquitectónicos

1. **Feature-Driven & Vertical Slices:** Cada dominio funcional (`landing`, `authentication`, `onboarding`, `dashboard`, `courses`, `learning`, `assessments`, `certificates`, `achievements`, `profile`, `administration`) es autónomo y lazy-loaded.
2. **Separación de Responsabilidades sin burocracia:**
   - **Presentation (`pages/`, `components/`):** UI pura (`OnPush`), Signal Inputs/Outputs, cero lógica de negocio ni `HttpClient` directo.
   - **Application / Facade (`application/` o `*.facade.ts`):** Solo en features con estado complejo (ej. `dashboard`, `learning`, `assessments`). Coordina llamadas API, estado con Signals y manejo de errores.
   - **Data Access (`data-access/` o `*.api.ts`):** Contratos DTO tipados, validación de respuestas en runtime (type guards / esquemas) y mapeo a modelos de UI.
   - **Domain (`domain/`):** Solo donde exista lógica pura relevante (ej. cálculo SM-2 de flashcards, parseo AST seguro de lecciones, reglas de desbloqueo de nodos).
3. **Single Source of Truth:** Un único `ThemeService`, un único `SessionStore` (SSR-safe), un único `Design System` consumido por todas las vistas.
4. **Cero dependencias circulares:** Regla estricta de importación:
   `features/*` → `design-system/`, `shared/`, `core/` (nunca `core` → `features`, nunca `design-system` → `features`, nunca `feature A` → internals de `feature B`).

---

## 2. Estructura Objetivo del Módulo Frontend

```text
frontend/kronlearn-app/
├── public/
│   ├── robots.txt
│   ├── sitemap.xml
│   └── assets/
│       ├── brand/            # Logotipo, isotipo, favicons
│       ├── icons/            # SVG originales 24x24 (ui, subjects, learning, achievements)
│       ├── illustrations/    # Escenas vectoriales educativas y estados vacíos
│       └── mascot/           # Mascota tecnológica KronLearn (estados expresivos)
├── src/
│   ├── styles/
│   │   ├── tokens/           # primitives.css, semantic.css, component.css
│   │   ├── themes/           # dark.css, light.css, high-contrast.css
│   │   ├── typography.css    # Nunito Sans, Inter, JetBrains Mono
│   │   └── motion.css        # Curvas y prefers-reduced-motion
│   └── app/
│       ├── core/
│       │   ├── auth/         # SessionStore (SSR-safe), guards funcionales
│       │   ├── http/         # Interceptors funcionales (apiPrefix, auth, error, retry)
│       │   ├── config/       # ENV_SERVICES, feature flags
│       │   ├── error/        # GlobalErrorHandler, ErrorTelemetry
│       │   └── platform/     # SafeStorageService (PLATFORM_ID-aware)
│       ├── design-system/
│       │   ├── foundations/  # ThemeService, IconRegistryService
│       │   ├── atoms/        # Button, Icon, Input, Checkbox, Radio, Switch, Badge, Avatar, Spinner, Skeleton, ProgressBar, Divider, Link
│       │   ├── molecules/    # FormField, SearchBox, PasswordField, CourseProgress, AchievementItem, LearningStat, Breadcrumb, SubjectSelector
│       │   ├── organisms/    # Header, Sidebar, Footer, CourseCard, LearningPath, LessonNavigation, EvaluationPanel, CertificatePreview, AiCourseGenerator
│       │   └── templates/    # PublicLayout, AuthLayout, StudentLayout, LearningLayout, EvaluationLayout, AdminLayout
│       ├── features/
│       │   ├── landing/
│       │   ├── authentication/
│       │   ├── onboarding/
│       │   ├── dashboard/
│       │   ├── courses/
│       │   ├── learning/     # Aula virtual, LessonRenderer AST, InteractiveSandbox, Flashcards
│       │   ├── assessments/  # Evaluaciones, rúbricas, retroalimentación
│       │   ├── certificates/ # Wallet, preview seguro, verificación pública
│       │   ├── achievements/ # Gamificación responsable, rachas, retos
│       │   ├── profile/      # Perfil educativo, portafolio público, privacidad
│       │   └── administration/
│       └── shared/           # Pipes/directivas transversales mínimas y utilidades puras
└── tests/
    ├── e2e/                  # Playwright
    ├── accessibility/        # axe-core
    └── visual/               # Regresión visual
```

---

## 3. Estrategia de Estado y Reactividad

- **Signals (estado síncrono y derivado):** `signal()`, `computed()`, `linkedSignal()`, `input()`, `output()`, `model()`. Uso por defecto en componentes y facades.
- **RxJS (flujos asíncronos complejos):** Orquestación HTTP (`switchMap`, `forkJoin`, `retry`), streams de eventos/SSE de generación IA, debounce en búsquedas. Siempre cerrados con `takeUntilDestroyed()` o consumidos con `toSignal()`.
- **Sin NgRx global innecesario:** La complejidad del estado de KronLearn se resuelve con Facades locales + `SessionStore` y `ThemeService` en `core/` sin introducir boilerplate Redux.

---

## 4. Estrategia de Renderizado Híbrido (SSR / SSG / CSR)

| Tipo de Ruta | Estrategia | Justificación |
|---|---|---|
| `/`, `/verify`, `/u/:handle` | **Prerender / SSR + Hydration** | SEO técnico, Open Graph, LCP < 2.5s, indexables (`/` y `/verify`). |
| `/login`, `/register` | **CSR o SSR ligero (`noindex`)** | Rápido acceso sin indexación en buscadores. |
| `/dashboard`, `/courses/*`, `/learning/*`, `/admin/*` | **CSR (`RenderMode.Client`, `noindex`)** | Requieren sesión autenticada y datos privados; elimina errores `localStorage` en SSR. |

---

## 5. Integración con Microservicios (Sin Cambios de Contrato en Fase 0)

El proxy Nginx (`nginx.conf`) mantiene el enrutamiento `/api/{auth,profile,gamification,levels,activities,notifications,evaluation,curriculum,certificates,coaching,challenges}/` con `resolver 127.0.0.11`. Todas las capas `*.api.ts` deben inyectar `ENV_SERVICES`, delegar autenticación en `authInterceptor` y validar respuestas críticas con Type Guards antes de exponerlas a la UI.
