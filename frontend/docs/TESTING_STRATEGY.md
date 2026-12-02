# TESTING_STRATEGY — Estrategia Integral de Pruebas y QA Automatizado

> **Estado actual:** Solo `9` archivos `.spec.ts` para `125` archivos fuente (`7.2%`), runner legado **Karma + Jasmine** y `playwright.config.ts` sin `@playwright/test` instalado en `package.json`.

---

## 1. Pirámide de Pruebas Objetivo

| Capa | Herramienta | Alcance y Prioridad |
|---|---|---|
| **Unit & Component Tests** | **Vitest** vía `@angular/build:unit-test` + `TestBed` | 100% de `design-system/`, `core/` (guards, interceptors, `SafeStorageService`, `ThemeService`, `SessionStore`), validadores de API/IA, algoritmo SM-2 y `LessonRenderer` AST. |
| **Integration & Contract Tests** | Vitest + `provideHttpClientTesting()` | Contratos DTO y type guards frente a payloads reales (válidos, malformados y errores `401/403/404/500`) de los 11 microservicios. |
| **End-to-End (E2E)** | **Playwright** (`@playwright/test`) | Recorridos críticos: 1) Landing → Registro → Onboarding (`/profile/init` → `detect` → `finalize`); 2) Login → Dashboard → Generar/Abrir curso → Lección → Evaluación; 3) Certificados y verificación pública (`/verify`); 4) Cambio de tema claro/oscuro persistente; 5) Acceso `/admin` con RBAC. |
| **Accessibility Tests** | **`@axe-core/playwright`** | Escaneo automático WCAG 2.2 AA en todas las vistas críticas (Light y Dark mode) + pruebas de navegación por teclado (`Tab`, `Escape`, focus trap). |
| **Visual Regression** | Playwright `toHaveScreenshot()` | Capturas de referencia en Desktop (`1440×900`) y Mobile (`390×844`) en temas `light` y `dark` para Landing, Login, Register, Profile Init, Dashboard y Design System. |
| **Security & Performance Tests** | `npm audit`, ESLint security/a11y, **Lighthouse CI** | Cero vulnerabilidades `high`/`critical`, budgets de bundle estrictos y umbrales Lighthouse (`Perf ≥ 90`, `A11y = 100`, `BP = 100`, `SEO = 100`). |

---

## 2. Política de Cobertura y Calidad

- **Comportamiento crítico sobre porcentajes artificiales:** Toda regla de negocio, guard de autenticación, interceptor, sanitización y flujo de estudiante debe tener pruebas que verifiquen resultados observables, no detalles de implementación.
- **Pruebas obligatorias por PR:**
  1. `npm run lint` (ESLint + template a11y)
  2. `npm run typecheck` (`tsc --noEmit`)
  3. `npm run test` (Vitest headless)
  4. `npm run build` (producción + budgets)
  5. `npm audit --audit-level=high`
- **Pruebas en ramas principales / pre-release:** Playwright E2E + `axe-core` + Visual Regression + Lighthouse CI contra el stack Docker Compose real.
