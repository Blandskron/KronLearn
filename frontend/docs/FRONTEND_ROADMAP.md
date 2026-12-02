# FRONTEND_ROADMAP — Plan Maestro de Evolución por Ciclos (Ciclos 0–9)

> **Estado actual:** **Ciclo 0 completado** (auditoría 100% de 255 archivos, arquitectura, estándares, design system, seguridad, rendimiento, QA y roadmap). La implementación inicia en **Ciclo 1** previa aprobación humana.

---

## Ciclo 0 — Auditoría y Línea Base (`COMPLETADO`)
- Inventario exhaustivo de 255 archivos ([`FRONTEND_FILE_INVENTORY.md`](FRONTEND_FILE_INVENTORY.md)).
- Auditoría técnica, de seguridad, rendimiento y a11y ([`FRONTEND_AUDIT.md`](FRONTEND_AUDIT.md)).
- Arquitectura objetivo, estándares Angular/TS, Design System, Atomic Design, Tokens, Iconografía, Ilustraciones, Landing, Learning Experience, A11y, Seguridad, Rendimiento, Testing y Quality Gates documentados + ADRs (`ADR-001`, `ADR-002`).

---

## Ciclo 1 — Fundamentos Técnicos, Seguridad de Dependencias y Limpieza Crítica

### `FE-C1-01` — Actualización Angular & Parcheo de 55 Vulnerabilidades (`P0`)
- **Problema & Evidencia:** `npm audit` reporta `5 critical` (`@angular/ssr`, `cross-spawn`, `piscina`, `proxy-addr`, `tar`) y `37 high` (`@angular/*` `20.3.0`); `Dockerfile` usa `node:20-alpine` y sobrescribe `index.html` con `login/index.html`.
- **Objetivo:** Cero vulnerabilidades `high`/`critical`, Angular actualizado (`20.3.35+` o `21.x`), `Dockerfile` en `node:22-alpine` sirviendo `/` real.
- **Dependencias:** Ninguna.
- **Archivos afectados:** `package.json`, `package-lock.json`, `Dockerfile`, `angular.json`.
- **Complejidad:** M · **Riesgos:** Cambios menores en APIs SSR/build.
- **Propuesta técnica:** `ng update @angular/core @angular/cli @angular/cdk @angular/ssr`, actualizar `Dockerfile` eliminando la copia de `login/index.html` sobre `index.html`.
- **Criterios de aceptación & Pruebas:** `npm audit --audit-level=high` = 0; `ng build` pasa; `GET http://localhost:4200/` sirve HTML de Landing.
- **Rollback:** Revertir `package.json`, `package-lock.json` y `Dockerfile` vía `git checkout`.
- **DoD:** Build Docker + smoke check en verde.

### `FE-C1-02` — ESLint 9 + `angular-eslint`, Vitest y TypeScript Estricto (`P0`)
- **Problema & Evidencia:** Sin linter; Karma/Jasmine legados; `44` ocurrencias de `any` en `23` archivos; faltan `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `useUnknownInCatchVariables` en `tsconfig.json`.
- **Objetivo:** Pipeline estático automatizado + runner Vitest + eliminación de `any` y archivos basura (`._dist`, `._node_modules`, `frontend/package-lock.json`).
- **Dependencias:** `FE-C1-01`.
- **Archivos afectados:** `eslint.config.js` (`CREATE`), `tsconfig.json`, `angular.json`, `package.json`, 23 archivos TS con `any`, 3 archivos residuales (`REMOVE`).
- **Complejidad:** L · **Riesgos:** Volumen inicial de errores de tipo estricto (activar flags en 2 pasos).
- **Propuesta técnica:** Configurar `angular-eslint` con reglas `prefer-on-push`, `no-explicit-any` y `template/accessibility-*`; migrar `test` a `@angular/build:unit-test` (Vitest) e instalar `@playwright/test`.
- **Criterios de aceptación & Pruebas:** `npm run lint`, `tsc --noEmit` y `npm run test` en `exit 0`; 0 archivos `._*`.
- **Rollback:** Mantener rama dedicada por sub-tarea.
- **DoD:** CI local verde con 9+ specs ejecutando en Vitest.

### `FE-C1-03` — SSR-Safe Storage, Limpieza RxJS y Sanitización Segura (`P0`)
- **Problema & Evidencia:** `ReferenceError: localStorage is not defined` en prerender (20 archivos); `24` archivos con `.subscribe()` sin limpieza; `certificates/preview/preview.page.ts:67` usa `bypassSecurityTrustResourceUrl` sin validar MIME.
- **Objetivo:** Cero errores SSR, cero memory leaks de suscripciones y validación MIME `application/pdf` estricta.
- **Dependencias:** `FE-C1-02`.
- **Archivos afectados:** `core/platform/safe-storage.service.ts` (`CREATE`), `token.store.ts`, `preview.page.ts`, 20 archivos con `localStorage`, 24 archivos con `.subscribe()`.
- **Complejidad:** M · **Riesgos:** Regresión de sesión en SSR vs browser.
- **Propuesta técnica:** Inyectar `SafeStorageService` (`isPlatformBrowser`), aplicar `takeUntilDestroyed()` / `toSignal()`, validar `blob.type === 'application/pdf'` y revocar object URLs en `DestroyRef`.
- **Criterios de aceptación & Pruebas:** `ng build` con 0 `ReferenceError` en prerender; tests Vitest de `SafeStorageService` y `PreviewPage`.
- **Rollback:** Revertir por archivo/servicio.
- **DoD:** Prerender limpio + Vitest verde.

---

## Ciclo 2 — KronLearn Adaptive Design System Foundations (`P1`)

### `FE-C2-01` — Arquitectura de Tokens 3-Tier, Tipografía y Temas (`P1`)
- **Problema & Evidencia:** `40/45` CSS con hex hardcodeados, `23` CSS con 0 `var(--*)`, fuentes externas sin self-hosting.
- **Objetivo:** Implementar `primitives.css`, `semantic.css`, `component.css`, `tokens.dtcg.json`, self-host de `Nunito Sans`, `Inter` y `JetBrains Mono`, y `ThemeService` (`light` / `dark` / `system` reactivo).
- **Dependencias:** `FE-C1-03`.
- **Archivos afectados:** `src/styles/tokens/*` (`CREATE`), `src/styles/themes/*` (`CREATE`), `public/assets/fonts/*` (`CREATE`), `src/styles.css`, `theme.service.ts`.
- **Complejidad:** M · **Riesgos:** Contraste insuficiente en tema claro.
- **Criterios de aceptación & Pruebas:** Ratio ≥ 4.5:1 verificado en todos los pares semánticos Light y Dark; test unitario de `ThemeService`.
- **Rollback:** Alias de compatibilidad en `tokens.css`.
- **DoD:** Cambio Light/Dark/System operativo y persistente en toda la app.

---

## Ciclo 3 — Atomic Design e Identidad Gráfica SVG (`P1`)

### `FE-C3-01` — Biblioteca Atoms, Molecules, Organisms y Templates (`P1`)
- **Problema & Evidencia:** Solo 5 componentes en `design-system/`; falta `kl-button`, `kl-input`, `kl-form-field`, `kl-icon`, `kl-header`, `kl-sidebar`, `kl-learning-path` y templates de layout.
- **Objetivo:** Construir los átomos, moléculas, organismos y 6 templates definidos en [`ATOMIC_DESIGN.md`](ATOMIC_DESIGN.md) con `OnPush`, Signals y Angular CDK A11y.
- **Dependencias:** `FE-C2-01`.
- **Archivos afectados:** `src/app/design-system/{atoms,molecules,organisms,templates}/*` (`CREATE`).
- **Complejidad:** XL · **Riesgos:** Sobreingeniería si no se valida consumo real.
- **Criterios de aceptación & Pruebas:** 100% de componentes con `.spec.ts` (Vitest) y cero errores `axe-core`.
- **Rollback:** Migración aditiva (no rompe vistas existentes hasta Ciclos 4–7).
- **DoD:** Catálogo interactivo (`/design-system` dev o Storybook) operativo.

### `FE-C3-02` — KronLearn Illustration System y Mascota Kroni (`P1`)
- **Problema & Evidencia:** `63` archivos usan emojis Unicode; `0` archivos SVG propios.
- **Objetivo:** Crear la biblioteca SVG optimizada con SVGO (`icons/ui`, `icons/subjects`, `icons/learning`, `icons/achievements`, `illustrations`, `mascot/kroni-*`) + `KlIconComponent`.
- **Dependencias:** `FE-C2-01`.
- **Archivos afectados:** `public/assets/{icons,illustrations,mascot}/*` (`CREATE`), `kl-icon.component.ts` (`CREATE`).
- **Complejidad:** L · **Riesgos:** Inyección XSS en SVG (mitigado por linter SVG en CI y sin `bypassSecurityTrustHtml`).
- **Criterios de aceptación & Pruebas:** Script CI verifica `0` `<script>`/`on*` en SVG; peso < 15 KB por ilustración.
- **Rollback:** Fallback a `lucide-angular` temporal.
- **DoD:** Todos los SVG renderizan nítidos en Light y Dark mode.

---

## Ciclo 4 — Public Experience & SEO Técnico (`P1`)

### `FE-C4-01` — Landing Page Internacional, SEO, `robots.txt` y `sitemap.xml` (`P1`)
- **Problema & Evidencia:** `landing.page.ts` carece de secciones de demo, cómo funciona, transparencia IA, FAQ y footer; faltan `robots.txt`, `sitemap.xml`, OG/Twitter Cards y JSON-LD.
- **Objetivo:** Implementar [`LANDING_PAGE_SPEC.md`](LANDING_PAGE_SPEC.md) sobre `kl-public-layout` con prerendering limpio.
- **Dependencias:** `FE-C3-01`, `FE-C3-02`.
- **Archivos afectados:** `features/landing/*`, `public/robots.txt` (`CREATE`), `public/sitemap.xml` (`CREATE`), `app.routes.ts` (lazy-load `login`/`register`).
- **Complejidad:** M · **Riesgos:** Regresión de LCP si las ilustraciones no se optimizan.
- **Criterios de aceptación & Pruebas:** Lighthouse SEO = 100, A11y = 100, Perf ≥ 90 en `/`; `noindex` en rutas privadas.
- **Rollback:** Revertir `features/landing/`.
- **DoD:** Landing validada en Desktop y Mobile, Light y Dark.

---

## Ciclo 5 — Student Experience (Auth, Onboarding, Dashboard y Perfil) (`P1`)

### `FE-C5-01` — Descomposición del Monolito Dashboard y Migración de Auth/Onboarding (`P1`)
- **Problema & Evidencia:** `dashboard.page.css` (`2,330` líneas, `44.4 kB`), `dashboard.page.ts` (`470` líneas, `Chart.js` en chunk `273.8 kB`), `finalize.page.css` (`461` líneas), `topbar.component.css` (`582` líneas), `37` HTML con `*ngIf`/`*ngFor`.
- **Objetivo:** Migrar `/login`, `/register`, `/profile/{init,detect,finalize}`, `topbar`/`layout` y `/dashboard` a los templates del Design System, `@if`/`@for`, `OnPush`, `@defer (on viewport)` para gráficas y `0` hex hardcodeados.
- **Dependencias:** `FE-C3-01`, `FE-C3-02`.
- **Archivos afectados:** `features/auth/*`, `features/profile/*`, `dashboard/*`, `core/layout/*`.
- **Complejidad:** XL · **Riesgos:** Regresiones en flujo de primer ingreso (`login` → `profile/init` → `dashboard`).
- **Criterios de aceptación & Pruebas:** `dashboard.page.css` < 12 kB; chunk `dashboard-page` ≤ 120 kB; E2E Playwright del flujo completo verde.
- **Rollback:** Feature branch con pruebas E2E antes de merge.
- **DoD:** Flujo estudiante 100% consistente en Light/Dark y teclado.

---

## Ciclo 6 — Learning Experience (Aula Virtual, Renderizado IA y Evaluaciones) (`P1`)

### `FE-C6-01` — Content Rendering System Multidisciplinario y Aula Virtual (`P1`)
- **Problema & Evidencia:** `lesson-renderer.component.ts` solo soporta 4 tipos de bloque; `cursos.api.ts` conserva rutas legadas; `evaluate.page.css` tiene `582` líneas.
- **Objetivo:** Extender `LessonRenderer` (AST seguro con `math`, `code`, `table`, `callout`, `quiz-inline` bajo `@defer`), migrar aula virtual a `LearningLayout` y evaluaciones a `EvaluationLayout`, y alinear `cursos.api.ts` a `/levels/me`.
- **Dependencias:** `FE-C5-01`.
- **Archivos afectados:** `features/cursos/*`, `features/entrenamiento/*`, `features/evaluation/*`, `features/actividad/*`.
- **Complejidad:** XL · **Riesgos:** Payloads IA inesperados (mitigado por validación runtime + fallback seguro).
- **Criterios de aceptación & Pruebas:** Cero `innerHTML`; tests unitarios para cada tipo de bloque AST y estados `ai-generating`/`error`/`retry`.
- **Rollback:** Mantener compatibilidad con bloques básicos en `LessonRenderer`.
- **DoD:** Lección multidisciplinaria + evaluación por rúbrica verificadas E2E.

---

## Ciclo 7 — Gamificación Responsable, Certificados y Administración (`P2`)

### `FE-C7-01` — Ruta Visual Gamificada, Wallet de Certificados y Consola Admin (`P2`)
- **Problema & Evidencia:** `mis-certificaciones.page.css` (`633` líneas), `my-challenges.page.ts` (5 subs sin cleanup), `admin-console.page.ts` (`355` líneas); sin `kl-learning-path` accesible.
- **Objetivo:** Consolidar `mis-certificaciones` + `certificates` en `features/certificates/`, implementar `kl-learning-path` (nodos + lista accesible), migrar `gamification`, `challenges`, `notifications`, `coaching` y `admin` al Design System.
- **Dependencias:** `FE-C6-01`.
- **Archivos afectados:** `features/certificates/*`, `features/mis-certificaciones/*`, `features/gamification/*`, `features/challenges/*`, `features/notifications/*`, `features/coaching/*`, `features/admin/*`.
- **Complejidad:** L · **Riesgos:** Romper rutas compartidas de certificados (mantener redirect `/mis-certificaciones` → `/certificates`).
- **Criterios de aceptación & Pruebas:** E2E de emisión/preview PDF/verificación `/verify` verde; 0 subs sin cleanup.
- **Rollback:** Mantener alias de rutas previas.
- **DoD:** Todas las vistas secundarias migradas a tokens y `OnPush`.

---

## Ciclo 8 — Consolidación de Calidad, Zoneless, Seguridad y A11y (`P1`)

### `FE-C8-01` — Habilitar Zoneless, Hardening CSP, Suite E2E + `axe-core` + Visual + LHCI (`P1`)
- **Problema & Evidencia:** `zone.js` activo; CSP con `unsafe-inline` en estilos; sin suite E2E/a11y/visual/LHCI en CI.
- **Objetivo:** Activar `provideZonelessChangeDetection()` (retirar `zone.js`), endurecer CSP/Trusted Types en `nginx.conf`, activar budgets estrictos en `angular.json` y ejecutar Playwright + `axe-core` + Visual Regression + Lighthouse CI.
- **Dependencias:** `FE-C7-01`.
- **Archivos afectados:** `app.config.ts`, `angular.json`, `nginx.conf`, `tests/{e2e,accessibility,visual}/*` (`CREATE`), `.github/workflows/*`.
- **Complejidad:** L · **Riesgos:** Detección de cambios en componentes de terceros (`chart.js`) bajo Zoneless.
- **Criterios de aceptación & Pruebas:** Initial bundle ≤ 300 kB; Lighthouse Perf ≥ 90, A11y = 100, BP = 100, SEO = 100; 0 violaciones `axe-core` critical/serious.
- **Rollback:** Restaurar `zone.js` en `angular.json` si algún flujo falla en Zoneless.
- **DoD:** Todos los Quality Gates verdes en CI.

---

## Ciclo 9 — Validación Final y Release Readiness (`P1`)

### `FE-C9-01` — Auditoría E2E Final, Documentación y Aprobación de Release (`P1`)
- **Objetivo:** Ejecutar validación integral contra Docker Compose completo, actualizar `FRONTEND_AUDIT.md`, `LIGHTHOUSE_AUDIT.md`, `TECHNICAL.md` y `CHANGELOG.md` con evidencias reproducibles y ejecutar `npx --yes kronforge validate . && npx --yes kronforge score .`.
- **Dependencias:** `FE-C8-01`.
- **Criterios de aceptación:** 100% de los 15 objetivos del plan maestro cumplidos con evidencia verificable.

---

## Matriz de Trazabilidad (Hallazgos → Tareas → Pruebas → Criterios de Aceptación)

| Hallazgo (Auditoría) | Tarea Roadmap | Prueba Requerida | Criterio de Aceptación |
|---|---|---|---|
| 55 vulnerabilidades `npm audit` (5 critical, 37 high) | `FE-C1-01` | `npm audit --audit-level=high` | 0 vulnerabilidades `high`/`critical` |
| `Dockerfile` sobrescribe `index.html` con `login` | `FE-C1-01`, `FE-C4-01` | Smoke HTTP `GET /` + Playwright | `/` sirve HTML prerenderizado de Landing |
| 44 `any` + falta ESLint + Karma legado | `FE-C1-02` | `npm run lint`, `tsc --noEmit`, Vitest | 0 errores lint/tipos; suite en Vitest |
| `localStorage` en SSR (20 archivos) + 24 `.subscribe()` sin cleanup | `FE-C1-03` | `ng build` SSR + Vitest `SafeStorageService` | 0 `ReferenceError` en prerender; 0 leaks |
| `bypassSecurityTrustResourceUrl` sin validar MIME (`preview.page.ts:67`) | `FE-C1-03` | Vitest `PreviewPage` (blob inválido rechazado) | Solo acepta `application/pdf` + revoca URL |
| 40/45 CSS con hex fijos + 23 CSS con 0 `var(--*)` | `FE-C2-01`, `FE-C5-01`, `FE-C7-01` | Auditoría CSS + Visual Regression Light/Dark | 0 hex hardcodeados; contraste ≥ 4.5:1 |
| 63 archivos con emojis Unicode / 0 SVG propios | `FE-C3-02` | Validador SVG CI + Visual Regression | Biblioteca SVG SVGO segura + Mascota Kroni |
| Monolito `dashboard.page.*` (2,330 CSS / 273.8 kB chunk) | `FE-C5-01`, `FE-C8-01` | `ng build` budgets + Lighthouse CI | `anyComponentStyle` ≤ 12 kB; chunk ≤ 120 kB |
| 37/43 HTML con `*ngIf`/`*ngFor`; 24 botones sin `type`; 2 `(click)` en `div` | `FE-C5-01`, `FE-C6-01`, `FE-C8-01` | `angular-eslint` + `@axe-core/playwright` | 0 `*ngIf/*ngFor`; 0 violaciones a11y critical/serious |
| Falta SEO, `robots.txt`, `sitemap.xml` y secciones Landing | `FE-C4-01` | Lighthouse CI SEO + verificación HTML | Lighthouse SEO = 100 en `/` y `/verify` |
| `zone.js` activo + solo 34.9% `OnPush` + 0 `@defer` | `FE-C5-01`–`FE-C8-01` | `ng build` + Playwright E2E + LHCI | 100% `OnPush`, Zoneless activo, Initial ≤ 300 kB |
