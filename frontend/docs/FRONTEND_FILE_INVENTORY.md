# FRONTEND_FILE_INVENTORY — Inventario Exhaustivo Archivo por Archivo

> **Fecha de auditoría:** 2026-12-02 · **Alcance:** 100% de los archivos propios bajo `frontend/` (excluyendo `node_modules/`, `.angular/`, `dist/`, `coverage/`, `.git/`).
> **Total de archivos inspeccionados:** **255** (0 archivos omitidos).

## Resumen por Acción Recomendada

| Acción | Cantidad | Porcentaje |
|---|---:|---:|
| `KEEP` | 86 | 33.7% |
| `IMPROVE` | 36 | 14.1% |
| `MIGRATE` | 69 | 27.1% |
| `REFACTOR` | 61 | 23.9% |
| `MERGE` | 0 | 0.0% |
| `REPLACE` | 0 | 0.0% |
| `REMOVE` | 3 | 1.2% |

## Archivos Nuevos Requeridos (`CREATE`)

| Ruta Propuesta | Prioridad | Propósito |
|---|---|---|
| `frontend/kronlearn-app/eslint.config.js` | `P0` | ESLint flat config + `angular-eslint` + `eslint-plugin-jsx-a11y` / template a11y |
| `frontend/kronlearn-app/src/styles/tokens/{primitives,semantic,component}.css` | `P1` | Arquitectura de Design Tokens de 3 niveles (DTCG-aligned) |
| `frontend/kronlearn-app/src/app/design-system/atoms/*` | `P1` | Átomos accesibles (Button, Input, Checkbox, Switch, Avatar, Spinner, Skeleton, Icon, Link) |
| `frontend/kronlearn-app/src/app/design-system/molecules/*` | `P2` | Moléculas (FormField, SearchBox, PasswordField, LearningStat, Breadcrumb, CourseProgress) |
| `frontend/kronlearn-app/src/app/design-system/organisms/*` | `P2` | Organismos (CourseCard, LearningPath, EvaluationPanel, CertificatePreview, AiCourseGenerator) |
| `frontend/kronlearn-app/src/app/design-system/templates/*` | `P2` | Templates de layout (Public, Auth, Student, Learning, Evaluation, Admin) |
| `frontend/kronlearn-app/public/assets/icons/**` | `P2` | Biblioteca SVG original 24x24 / 64x64 / 128x128 optimizada con SVGO |
| `frontend/kronlearn-app/public/robots.txt` & `sitemap.xml` | `P2` | SEO técnico para rutas públicas (`/`, `/verify`) excluyendo rutas privadas |

## Inventario Completo Verificable (255 archivos)

| # | Ruta | Dominio | Líneas | Bytes | Acción | Prioridad | Evidencia y Hallazgos |
|---:|---|---|---:|---:|---|---|---|
| 1 | `frontend/.agents/skills/universal-frontend-features/SKILL.md` | `governance/skills` | 14 | 623 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 2 | `frontend/AGENTS.md` | `root/meta` | 17 | 1031 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 3 | `frontend/COPYRIGHT` | `root/meta` | 9 | 475 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 4 | `frontend/README.md` | `root/meta` | 23 | 629 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 5 | `frontend/docs/ACCESSIBILITY.md` | `docs` | 8 | 741 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 6 | `frontend/docs/COMPONENT_CATALOG.md` | `docs` | 18 | 2623 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 7 | `frontend/docs/DESIGN_SYSTEM.md` | `docs` | 15 | 1155 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 8 | `frontend/docs/DESIGN_TOKENS.md` | `docs` | 21 | 1293 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 9 | `frontend/docs/FRONTEND_ARCHITECTURE.md` | `docs` | 7 | 801 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 10 | `frontend/docs/LIGHTHOUSE_AUDIT.md` | `docs` | 29 | 1861 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 11 | `frontend/docs/QUALITY_GATES.md` | `docs` | 10 | 394 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 12 | `frontend/docs/TECHNICAL.md` | `docs` | 18 | 1104 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 13 | `frontend/kronlearn-app/._dist` | `root/meta` | 0 | 163 | `REMOVE` | `P1` | Archivo residual/huérfano (macOS AppleDouble o lockfile vacío fuera de kronlearn-app) |
| 14 | `frontend/kronlearn-app/._node_modules` | `root/meta` | 0 | 163 | `REMOVE` | `P1` | Archivo residual/huérfano (macOS AppleDouble o lockfile vacío fuera de kronlearn-app) |
| 15 | `frontend/kronlearn-app/.dockerignore` | `root/meta` | 14 | 125 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 16 | `frontend/kronlearn-app/.editorconfig` | `root/meta` | 17 | 314 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 17 | `frontend/kronlearn-app/.gitignore` | `root/meta` | 42 | 587 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 18 | `frontend/kronlearn-app/.vscode/extensions.json` | `root/meta` | 4 | 130 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 19 | `frontend/kronlearn-app/.vscode/launch.json` | `root/meta` | 20 | 470 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 20 | `frontend/kronlearn-app/.vscode/tasks.json` | `root/meta` | 42 | 938 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 21 | `frontend/kronlearn-app/Dockerfile` | `config/build` | 63 | 1816 | `REFACTOR` | `P0` | Sobrescribe `index.html` con `login/index.html` y usa `node:20-alpine` (desalineado con LTS 22/24) |
| 22 | `frontend/kronlearn-app/angular.json` | `config/build` | 129 | 3907 | `IMPROVE` | `P1` | Budgets laxos (`2MB`/`5MB` initial, `50kB` style), builder Karma legado y `zone.js` activo |
| 23 | `frontend/kronlearn-app/build-angular.sh` | `config/build` | 45 | 1631 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 24 | `frontend/kronlearn-app/e2e/smoke.spec.ts` | `tests/e2e` | 18 | 653 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 25 | `frontend/kronlearn-app/nginx.conf` | `config/build` | 111 | 3610 | `IMPROVE` | `P1` | Agregar CSP sin `unsafe-inline` en producción, headers HSTS/COOP y cache tuning |
| 26 | `frontend/kronlearn-app/package-lock.json` | `config/build` | 10124 | 351765 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 27 | `frontend/kronlearn-app/package.json` | `config/build` | 64 | 1666 | `MIGRATE` | `P0` | 55 vulnerabilidades (`5 critical`, `37 high`), Karma/Jasmine legados, falta `@playwright/test` y ESLint |
| 28 | `frontend/kronlearn-app/playwright.config.ts` | `config/build` | 16 | 377 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 29 | `frontend/kronlearn-app/proxy.conf.json` | `config/build` | 91 | 1882 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 30 | `frontend/kronlearn-app/public/favicon.ico` | `assets` | 0 | 15086 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 31 | `frontend/kronlearn-app/src/app/app.config.server.ts` | `root/meta` | 12 | 438 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 32 | `frontend/kronlearn-app/src/app/app.css` | `root/meta` | 22 | 360 | `MIGRATE` | `P1` | 2 hex hardcodeados; 0 tokens `var(--*)` |
| 33 | `frontend/kronlearn-app/src/app/app.html` | `root/meta` | 3 | 96 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 34 | `frontend/kronlearn-app/src/app/app.routes.server.ts` | `root/meta` | 40 | 1713 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 35 | `frontend/kronlearn-app/src/app/app.routes.ts` | `root/meta` | 57 | 3735 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 36 | `frontend/kronlearn-app/src/app/app.spec.ts` | `root/meta` | 26 | 842 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 37 | `frontend/kronlearn-app/src/app/app.ts` | `root/meta` | 17 | 617 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 38 | `frontend/kronlearn-app/src/app/core/auth/admin.guard.ts` | `core` | 21 | 579 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 39 | `frontend/kronlearn-app/src/app/core/auth/auth.guard.spec.ts` | `core` | 31 | 1191 | `REFACTOR` | `P1` | `any` (2) en L[18, 28]; acceso directo storage en L[8] (riesgo SSR) |
| 40 | `frontend/kronlearn-app/src/app/core/auth/auth.guard.ts` | `core` | 44 | 1440 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 41 | `frontend/kronlearn-app/src/app/core/auth/auth.service.ts` | `core` | 99 | 2515 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 42 | `frontend/kronlearn-app/src/app/core/auth/profile.guard.ts` | `core` | 37 | 1404 | `IMPROVE` | `P2` | `console.*` en L[22, 25, 30] |
| 43 | `frontend/kronlearn-app/src/app/core/auth/token.store.ts` | `core` | 62 | 1474 | `REFACTOR` | `P1` | acceso directo storage en L[13, 15, 22] (riesgo SSR) |
| 44 | `frontend/kronlearn-app/src/app/core/config/app.config.ts` | `core` | 21 | 1085 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 45 | `frontend/kronlearn-app/src/app/core/config/environment.token.ts` | `core` | 14 | 470 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 46 | `frontend/kronlearn-app/src/app/core/error/global-error.handler.ts` | `core` | 14 | 492 | `IMPROVE` | `P2` | `console.*` en L[9] |
| 47 | `frontend/kronlearn-app/src/app/core/http/api-prefix.interceptor.ts` | `core` | 12 | 485 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 48 | `frontend/kronlearn-app/src/app/core/http/auth.interceptor.ts` | `core` | 16 | 449 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 49 | `frontend/kronlearn-app/src/app/core/http/error.interceptor.ts` | `core` | 56 | 2068 | `IMPROVE` | `P2` | `console.*` en L[36, 50] |
| 50 | `frontend/kronlearn-app/src/app/core/layout/layout.component.css` | `core` | 85 | 1582 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 51 | `frontend/kronlearn-app/src/app/core/layout/layout.component.html` | `core` | 14 | 399 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[1] |
| 52 | `frontend/kronlearn-app/src/app/core/layout/layout.component.ts` | `core` | 38 | 1219 | `IMPROVE` | `P2` | sin `OnPush`; sin `.spec.ts` |
| 53 | `frontend/kronlearn-app/src/app/core/layout/topbar/topbar.component.css` | `core` | 582 | 10230 | `REFACTOR` | `P1` | hoja monolítica (582 líneas); 37 hex hardcodeados |
| 54 | `frontend/kronlearn-app/src/app/core/layout/topbar/topbar.component.html` | `core` | 204 | 7441 | `REFACTOR` | `P1` | `(click)` en elemento no interactivo L[90]; `*ngIf/*ngFor` legado (8) L[73, 90, 158, 172] |
| 55 | `frontend/kronlearn-app/src/app/core/layout/topbar/topbar.component.ts` | `core` | 158 | 3982 | `IMPROVE` | `P2` | sin `OnPush`; sin `.spec.ts` |
| 56 | `frontend/kronlearn-app/src/app/core/privacy/privacy.api.spec.ts` | `core` | 39 | 1496 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 57 | `frontend/kronlearn-app/src/app/core/privacy/privacy.api.ts` | `core` | 79 | 2427 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 58 | `frontend/kronlearn-app/src/app/core/state/app-events.service.ts` | `core` | 23 | 596 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 59 | `frontend/kronlearn-app/src/app/core/state/user.store.spec.ts` | `core` | 20 | 720 | `REFACTOR` | `P1` | `any` (1) en L[10]; acceso directo storage en L[5, 7, 14, 18] (riesgo SSR) |
| 60 | `frontend/kronlearn-app/src/app/core/state/user.store.ts` | `core` | 36 | 959 | `REFACTOR` | `P1` | acceso directo storage en L[7, 8, 9, 24] (riesgo SSR) |
| 61 | `frontend/kronlearn-app/src/app/dashboard/dashboard.page.css` | `feature:dashboard` | 2330 | 44407 | `REFACTOR` | `P1` | hoja monolítica (2330 líneas); 111 hex hardcodeados; 0 tokens `var(--*)` |
| 62 | `frontend/kronlearn-app/src/app/dashboard/dashboard.page.html` | `feature:dashboard` | 439 | 18234 | `REFACTOR` | `P1` | `*ngIf/*ngFor` legado (18) L[12, 15, 23, 36]; `<button>` sin `type` L[171, 179, 316, 381]; 16 emojis (migrar a SVG); template extenso (439 líneas) |
| 63 | `frontend/kronlearn-app/src/app/dashboard/dashboard.page.ts` | `feature:dashboard` | 470 | 17542 | `REFACTOR` | `P1` | `any` (1) en L[178]; acceso directo storage en L[74, 118, 166, 169] (riesgo SSR); `.subscribe()` sin cleanup en L[75]; sin `OnPush`; `console.*` en L[78, 81, 87]; monolítico (470 líneas); sin `.spec.ts` |
| 64 | `frontend/kronlearn-app/src/app/design-system/components/ai-badge.component.ts` | `design-system` | 23 | 722 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 65 | `frontend/kronlearn-app/src/app/design-system/components/badge.component.ts` | `design-system` | 56 | 1591 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 66 | `frontend/kronlearn-app/src/app/design-system/components/bento-card.component.ts` | `design-system` | 67 | 1917 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 67 | `frontend/kronlearn-app/src/app/design-system/components/progress-tracker.component.spec.ts` | `design-system` | 21 | 813 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 68 | `frontend/kronlearn-app/src/app/design-system/components/progress-tracker.component.ts` | `design-system` | 57 | 1717 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 69 | `frontend/kronlearn-app/src/app/design-system/components/state-view.component.ts` | `design-system` | 70 | 2821 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 70 | `frontend/kronlearn-app/src/app/design-system/index.ts` | `design-system` | 6 | 287 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 71 | `frontend/kronlearn-app/src/app/design-system/theme.service.ts` | `design-system` | 59 | 1673 | `REFACTOR` | `P1` | acceso directo storage en L[31, 50] (riesgo SSR) |
| 72 | `frontend/kronlearn-app/src/app/design-system/tokens.css` | `design-system` | 81 | 2782 | `REFACTOR` | `P1` | Expandir a tokens 3-tier (Primitive/Semantic/Component) + paleta KronLearn Adaptive DS |
| 73 | `frontend/kronlearn-app/src/app/features/actividad/actividad.api.ts` | `feature:actividad` | 38 | 1091 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 74 | `frontend/kronlearn-app/src/app/features/actividad/list/list.page.css` | `feature:actividad` | 42 | 655 | `MIGRATE` | `P1` | 2 hex hardcodeados; 0 tokens `var(--*)` |
| 75 | `frontend/kronlearn-app/src/app/features/actividad/list/list.page.html` | `feature:actividad` | 5 | 236 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[1]; `<button>` sin `type` L[4] |
| 76 | `frontend/kronlearn-app/src/app/features/actividad/list/list.page.ts` | `feature:actividad` | 34 | 894 | `IMPROVE` | `P2` | sin `OnPush`; `console.*` en L[25]; sin `.spec.ts` |
| 77 | `frontend/kronlearn-app/src/app/features/actividad/play/play.page.css` | `feature:actividad` | 244 | 4254 | `MIGRATE` | `P1` | 18 hex hardcodeados; 0 tokens `var(--*)` |
| 78 | `frontend/kronlearn-app/src/app/features/actividad/play/play.page.html` | `feature:actividad` | 63 | 1513 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (6) L[1, 14, 19, 40]; 3 emojis (migrar a SVG) |
| 79 | `frontend/kronlearn-app/src/app/features/actividad/play/play.page.ts` | `feature:actividad` | 136 | 3751 | `IMPROVE` | `P2` | sin `OnPush`; `console.*` en L[51]; sin `.spec.ts` |
| 80 | `frontend/kronlearn-app/src/app/features/actividad/routes.ts` | `feature:actividad` | 9 | 351 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 81 | `frontend/kronlearn-app/src/app/features/admin/admin-console.page.ts` | `feature:admin` | 355 | 11981 | `REFACTOR` | `P1` | monolítico (355 líneas); sin `.spec.ts` |
| 82 | `frontend/kronlearn-app/src/app/features/admin/course-authoring-studio.component.ts` | `feature:admin` | 111 | 4230 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 83 | `frontend/kronlearn-app/src/app/features/auth/auth.api.ts` | `feature:auth` | 42 | 1217 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 84 | `frontend/kronlearn-app/src/app/features/auth/auth.routes.ts` | `feature:auth` | 20 | 454 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 85 | `frontend/kronlearn-app/src/app/features/auth/login/login-ai-panel.css` | `feature:auth` | 207 | 3636 | `MIGRATE` | `P2` | 11 hex hardcodeados |
| 86 | `frontend/kronlearn-app/src/app/features/auth/login/login-layout.css` | `feature:auth` | 255 | 4615 | `MIGRATE` | `P2` | 5 hex hardcodeados |
| 87 | `frontend/kronlearn-app/src/app/features/auth/login/login.page.html` | `feature:auth` | 145 | 4356 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (2) L[96, 126]; 8 emojis (migrar a SVG) |
| 88 | `frontend/kronlearn-app/src/app/features/auth/login/login.page.ts` | `feature:auth` | 109 | 3441 | `REFACTOR` | `P1` | acceso directo storage en L[48, 52] (riesgo SSR); `.subscribe()` sin cleanup en L[75]; sin `OnPush`; `console.*` en L[55, 90]; sin `.spec.ts` |
| 89 | `frontend/kronlearn-app/src/app/features/auth/models.ts` | `feature:auth` | 54 | 870 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 90 | `frontend/kronlearn-app/src/app/features/auth/profile/profile.page.css` | `feature:auth` | 152 | 2954 | `MIGRATE` | `P1` | 17 hex hardcodeados; 0 tokens `var(--*)` |
| 91 | `frontend/kronlearn-app/src/app/features/auth/profile/profile.page.html` | `feature:auth` | 62 | 1755 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (3) L[7, 35, 38] |
| 92 | `frontend/kronlearn-app/src/app/features/auth/profile/profile.page.ts` | `feature:auth` | 42 | 1086 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[24]; sin `OnPush`; sin `.spec.ts` |
| 93 | `frontend/kronlearn-app/src/app/features/auth/register/register.page.css` | `feature:auth` | 242 | 4344 | `MIGRATE` | `P2` | 2 hex hardcodeados |
| 94 | `frontend/kronlearn-app/src/app/features/auth/register/register.page.html` | `feature:auth` | 95 | 3297 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (6) L[40, 54, 78, 84]; 4 emojis (migrar a SVG) |
| 95 | `frontend/kronlearn-app/src/app/features/auth/register/register.page.ts` | `feature:auth` | 70 | 2279 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[56]; sin `OnPush`; `console.*` en L[58, 63]; sin `.spec.ts` |
| 96 | `frontend/kronlearn-app/src/app/features/certificates/certificates.api.ts` | `feature:certificates` | 46 | 1827 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 97 | `frontend/kronlearn-app/src/app/features/certificates/components/certificate-wallet.component.spec.ts` | `feature:certificates` | 35 | 1223 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 98 | `frontend/kronlearn-app/src/app/features/certificates/components/certificate-wallet.component.ts` | `feature:certificates` | 187 | 6057 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 99 | `frontend/kronlearn-app/src/app/features/certificates/download/download.page.css` | `feature:certificates` | 7 | 479 | `MIGRATE` | `P1` | 4 hex hardcodeados |
| 100 | `frontend/kronlearn-app/src/app/features/certificates/download/download.page.html` | `feature:certificates` | 16 | 613 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (3) L[10, 11, 15]; `<button>` sin `type` L[9] |
| 101 | `frontend/kronlearn-app/src/app/features/certificates/download/download.page.ts` | `feature:certificates` | 50 | 1503 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[36]; sin `OnPush`; sin `.spec.ts` |
| 102 | `frontend/kronlearn-app/src/app/features/certificates/html/html.page.css` | `feature:certificates` | 8 | 591 | `MIGRATE` | `P1` | 6 hex hardcodeados |
| 103 | `frontend/kronlearn-app/src/app/features/certificates/html/html.page.html` | `feature:certificates` | 51 | 1781 | `IMPROVE` | `P2` | `<button>` sin `type` L[21] |
| 104 | `frontend/kronlearn-app/src/app/features/certificates/html/html.page.ts` | `feature:certificates` | 64 | 1990 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[34, 50]; sin `.spec.ts` |
| 105 | `frontend/kronlearn-app/src/app/features/certificates/issue/issue.page.css` | `feature:certificates` | 10 | 655 | `MIGRATE` | `P1` | 6 hex hardcodeados |
| 106 | `frontend/kronlearn-app/src/app/features/certificates/issue/issue.page.html` | `feature:certificates` | 42 | 1492 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (4) L[26, 27, 31, 33]; `<button>` sin `type` L[25]; 1 emojis (migrar a SVG) |
| 107 | `frontend/kronlearn-app/src/app/features/certificates/issue/issue.page.ts` | `feature:certificates` | 43 | 1211 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[35]; sin `OnPush`; sin `.spec.ts` |
| 108 | `frontend/kronlearn-app/src/app/features/certificates/models.ts` | `feature:certificates` | 16 | 526 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 109 | `frontend/kronlearn-app/src/app/features/certificates/preview/preview.page.css` | `feature:certificates` | 160 | 2915 | `MIGRATE` | `P1` | 6 hex hardcodeados; 0 tokens `var(--*)` |
| 110 | `frontend/kronlearn-app/src/app/features/certificates/preview/preview.page.html` | `feature:certificates` | 37 | 1097 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (4) L[11, 13, 19, 29]; `<button>` sin `type` L[4, 23]; 1 emojis (migrar a SVG) |
| 111 | `frontend/kronlearn-app/src/app/features/certificates/preview/preview.page.ts` | `feature:certificates` | 102 | 3192 | `REFACTOR` | `P0` | bypassSecurityTrust en L[67]; `console.*` en L[92]; sin `.spec.ts` |
| 112 | `frontend/kronlearn-app/src/app/features/certificates/routes.ts` | `feature:certificates` | 11 | 783 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 113 | `frontend/kronlearn-app/src/app/features/certificates/verify/verify.page.css` | `feature:certificates` | 9 | 673 | `MIGRATE` | `P1` | 6 hex hardcodeados |
| 114 | `frontend/kronlearn-app/src/app/features/certificates/verify/verify.page.html` | `feature:certificates` | 26 | 1003 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (4) L[10, 11, 15, 17]; `<button>` sin `type` L[9] |
| 115 | `frontend/kronlearn-app/src/app/features/certificates/verify/verify.page.ts` | `feature:certificates` | 37 | 1114 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[29]; sin `OnPush`; sin `.spec.ts` |
| 116 | `frontend/kronlearn-app/src/app/features/challenges/challenges.api.ts` | `feature:challenges` | 43 | 1430 | `REFACTOR` | `P1` | `any` (2) en L[12, 27] |
| 117 | `frontend/kronlearn-app/src/app/features/challenges/my-challenges/my-challenges.page.css` | `feature:challenges` | 121 | 2099 | `MIGRATE` | `P1` | 17 hex hardcodeados; 0 tokens `var(--*)` |
| 118 | `frontend/kronlearn-app/src/app/features/challenges/my-challenges/my-challenges.page.html` | `feature:challenges` | 76 | 2290 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (9) L[7, 10, 14, 15]; 3 emojis (migrar a SVG) |
| 119 | `frontend/kronlearn-app/src/app/features/challenges/my-challenges/my-challenges.page.ts` | `feature:challenges` | 116 | 3062 | `REFACTOR` | `P1` | `any` (2) en L[57, 115]; `.subscribe()` sin cleanup en L[42, 56, 78, 95]; sin `OnPush`; sin `.spec.ts` |
| 120 | `frontend/kronlearn-app/src/app/features/challenges/routes.ts` | `feature:challenges` | 20 | 549 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 121 | `frontend/kronlearn-app/src/app/features/challenges/send/send.page.css` | `feature:challenges` | 13 | 209 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 122 | `frontend/kronlearn-app/src/app/features/challenges/send/send.page.html` | `feature:challenges` | 39 | 1093 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (3) L[6, 8, 17]; 1 emojis (migrar a SVG) |
| 123 | `frontend/kronlearn-app/src/app/features/challenges/send/send.page.ts` | `feature:challenges` | 70 | 1883 | `REFACTOR` | `P1` | `any` (1) en L[34]; `.subscribe()` sin cleanup en L[33, 59]; sin `OnPush`; sin `.spec.ts` |
| 124 | `frontend/kronlearn-app/src/app/features/challenges/update-status/update-status.page.css` | `feature:challenges` | 12 | 196 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 125 | `frontend/kronlearn-app/src/app/features/challenges/update-status/update-status.page.html` | `feature:challenges` | 17 | 509 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[16]; `<button>` sin `type` L[14]; 2 emojis (migrar a SVG) |
| 126 | `frontend/kronlearn-app/src/app/features/challenges/update-status/update-status.page.ts` | `feature:challenges` | 43 | 1292 | `REFACTOR` | `P1` | `any` (2) en L[26, 31]; `.subscribe()` sin cleanup en L[31]; sin `OnPush`; sin `.spec.ts` |
| 127 | `frontend/kronlearn-app/src/app/features/coaching/chats/chats.page.css` | `feature:coaching` | 529 | 9899 | `REFACTOR` | `P1` | hoja monolítica (529 líneas); 17 hex hardcodeados |
| 128 | `frontend/kronlearn-app/src/app/features/coaching/chats/chats.page.html` | `feature:coaching` | 108 | 3641 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (8) L[21, 24, 32, 35]; `<button>` sin `type` L[81, 84, 87, 102]; 7 emojis (migrar a SVG) |
| 129 | `frontend/kronlearn-app/src/app/features/coaching/chats/chats.page.ts` | `feature:coaching` | 154 | 4221 | `REFACTOR` | `P1` | `any` (4) en L[46, 80, 99, 108]; acceso directo storage en L[53] (riesgo SSR); sin `OnPush`; sin `.spec.ts` |
| 130 | `frontend/kronlearn-app/src/app/features/coaching/coaching.api.ts` | `feature:coaching` | 81 | 2097 | `REFACTOR` | `P1` | `any` (1) en L[71]; acceso directo storage en L[38] (riesgo SSR) |
| 131 | `frontend/kronlearn-app/src/app/features/coaching/routes.ts` | `feature:coaching` | 14 | 260 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 132 | `frontend/kronlearn-app/src/app/features/curriculum/approve-level/approve-level.page.css` | `feature:curriculum` | 404 | 7829 | `MIGRATE` | `P2` | 11 hex hardcodeados |
| 133 | `frontend/kronlearn-app/src/app/features/curriculum/approve-level/approve-level.page.html` | `feature:curriculum` | 72 | 2289 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[61]; 7 emojis (migrar a SVG) |
| 134 | `frontend/kronlearn-app/src/app/features/curriculum/approve-level/approve-level.page.ts` | `feature:curriculum` | 24 | 737 | `REFACTOR` | `P1` | `any` (1) en L[19]; `.subscribe()` sin cleanup en L[22]; sin `OnPush`; sin `.spec.ts` |
| 135 | `frontend/kronlearn-app/src/app/features/curriculum/components/ai-course-generator.component.ts` | `feature:curriculum` | 140 | 4542 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 136 | `frontend/kronlearn-app/src/app/features/curriculum/curriculum.api.ts` | `feature:curriculum` | 117 | 3294 | `REFACTOR` | `P1` | `any` (6) en L[22, 23, 51, 58, 65]; `console.*` en L[106] |
| 137 | `frontend/kronlearn-app/src/app/features/curriculum/generate-route/generate-route.page.css` | `feature:curriculum` | 385 | 7359 | `MIGRATE` | `P2` | 10 hex hardcodeados |
| 138 | `frontend/kronlearn-app/src/app/features/curriculum/generate-route/generate-route.page.html` | `feature:curriculum` | 61 | 1867 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[50]; 4 emojis (migrar a SVG) |
| 139 | `frontend/kronlearn-app/src/app/features/curriculum/generate-route/generate-route.page.ts` | `feature:curriculum` | 23 | 684 | `REFACTOR` | `P1` | `any` (1) en L[18]; `.subscribe()` sin cleanup en L[21]; sin `OnPush`; sin `.spec.ts` |
| 140 | `frontend/kronlearn-app/src/app/features/curriculum/routes.ts` | `feature:curriculum` | 15 | 447 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 141 | `frontend/kronlearn-app/src/app/features/cursos/components/feedback-modal/feedback-modal.component.css` | `feature:cursos` | 547 | 9776 | `REFACTOR` | `P1` | hoja monolítica (547 líneas); 20 hex hardcodeados; 0 tokens `var(--*)` |
| 142 | `frontend/kronlearn-app/src/app/features/cursos/components/feedback-modal/feedback-modal.component.html` | `feature:cursos` | 115 | 5249 | `REFACTOR` | `P1` | `(click)` en elemento no interactivo L[1, 2]; `*ngIf/*ngFor` legado (3) L[47, 63, 75]; `<button>` sin `type` L[100, 104]; 6 emojis (migrar a SVG) |
| 143 | `frontend/kronlearn-app/src/app/features/cursos/components/feedback-modal/feedback-modal.component.ts` | `feature:cursos` | 55 | 2100 | `IMPROVE` | `P2` | sin `OnPush`; sin `.spec.ts` |
| 144 | `frontend/kronlearn-app/src/app/features/cursos/components/interactive-sandbox.component.ts` | `feature:cursos` | 108 | 4107 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 145 | `frontend/kronlearn-app/src/app/features/cursos/components/lesson-renderer.component.spec.ts` | `feature:cursos` | 25 | 949 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 146 | `frontend/kronlearn-app/src/app/features/cursos/components/lesson-renderer.component.ts` | `feature:cursos` | 124 | 3872 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 147 | `frontend/kronlearn-app/src/app/features/cursos/cursos.api.ts` | `feature:cursos` | 137 | 3265 | `REFACTOR` | `P1` | acceso directo storage en L[83] (riesgo SSR) |
| 148 | `frontend/kronlearn-app/src/app/features/cursos/list/list.page.css` | `feature:cursos` | 136 | 2190 | `MIGRATE` | `P1` | 17 hex hardcodeados; 0 tokens `var(--*)` |
| 149 | `frontend/kronlearn-app/src/app/features/cursos/list/list.page.html` | `feature:cursos` | 30 | 815 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (3) L[3, 5, 8]; 3 emojis (migrar a SVG) |
| 150 | `frontend/kronlearn-app/src/app/features/cursos/list/list.page.ts` | `feature:cursos` | 46 | 1392 | `REFACTOR` | `P1` | acceso directo storage en L[23] (riesgo SSR); sin `OnPush`; `console.*` en L[36]; sin `.spec.ts` |
| 151 | `frontend/kronlearn-app/src/app/features/cursos/niveles/niveles.page.css` | `feature:cursos` | 152 | 2283 | `MIGRATE` | `P1` | 17 hex hardcodeados; 0 tokens `var(--*)` |
| 152 | `frontend/kronlearn-app/src/app/features/cursos/niveles/niveles.page.html` | `feature:cursos` | 30 | 813 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[8]; 3 emojis (migrar a SVG) |
| 153 | `frontend/kronlearn-app/src/app/features/cursos/niveles/niveles.page.ts` | `feature:cursos` | 33 | 1015 | `REFACTOR` | `P1` | acceso directo storage en L[23] (riesgo SSR); sin `OnPush`; sin `.spec.ts` |
| 154 | `frontend/kronlearn-app/src/app/features/cursos/preguntas/preguntas.page.css` | `feature:cursos` | 293 | 4317 | `MIGRATE` | `P1` | 30 hex hardcodeados; 0 tokens `var(--*)` |
| 155 | `frontend/kronlearn-app/src/app/features/cursos/preguntas/preguntas.page.html` | `feature:cursos` | 72 | 2295 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (7) L[3, 6, 16, 25]; `<button>` sin `type` L[30, 34, 59]; 9 emojis (migrar a SVG) |
| 156 | `frontend/kronlearn-app/src/app/features/cursos/preguntas/preguntas.page.ts` | `feature:cursos` | 208 | 7453 | `REFACTOR` | `P1` | `any` (1) en L[70]; acceso directo storage en L[148, 157] (riesgo SSR); `.subscribe()` sin cleanup en L[58]; sin `OnPush`; `console.*` en L[71, 86, 187]; sin `.spec.ts` |
| 157 | `frontend/kronlearn-app/src/app/features/cursos/resultado/resultado.page.css` | `feature:cursos` | 106 | 1615 | `MIGRATE` | `P1` | 8 hex hardcodeados; 0 tokens `var(--*)` |
| 158 | `frontend/kronlearn-app/src/app/features/cursos/resultado/resultado.page.html` | `feature:cursos` | 12 | 375 | `IMPROVE` | `P2` | `<button>` sin `type` L[10]; 2 emojis (migrar a SVG) |
| 159 | `frontend/kronlearn-app/src/app/features/cursos/resultado/resultado.page.ts` | `feature:cursos` | 28 | 780 | `IMPROVE` | `P2` | sin `OnPush`; sin `.spec.ts` |
| 160 | `frontend/kronlearn-app/src/app/features/cursos/routes.ts` | `feature:cursos` | 14 | 698 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 161 | `frontend/kronlearn-app/src/app/features/cursos/workspace/workspace.page.ts` | `feature:cursos` | 299 | 10687 | `REFACTOR` | `P1` | acceso directo storage en L[237, 257, 261, 266] (riesgo SSR); sin `.spec.ts` |
| 162 | `frontend/kronlearn-app/src/app/features/discusion/discusion.api.ts` | `feature:discusion` | 48 | 1458 | `REFACTOR` | `P1` | acceso directo storage en L[18] (riesgo SSR) |
| 163 | `frontend/kronlearn-app/src/app/features/discusion/list/list.page.css` | `feature:discusion` | 224 | 4025 | `MIGRATE` | `P1` | 18 hex hardcodeados; 0 tokens `var(--*)` |
| 164 | `frontend/kronlearn-app/src/app/features/discusion/list/list.page.html` | `feature:discusion` | 37 | 1033 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (2) L[1, 12]; `<button>` sin `type` L[31]; 2 emojis (migrar a SVG) |
| 165 | `frontend/kronlearn-app/src/app/features/discusion/list/list.page.ts` | `feature:discusion` | 66 | 1726 | `IMPROVE` | `P2` | sin `OnPush`; `console.*` en L[39, 58]; sin `.spec.ts` |
| 166 | `frontend/kronlearn-app/src/app/features/discusion/models.ts` | `feature:discusion` | 13 | 237 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 167 | `frontend/kronlearn-app/src/app/features/discusion/routes.ts` | `feature:discusion` | 6 | 170 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 168 | `frontend/kronlearn-app/src/app/features/entrenamiento/detail/detail.page.css` | `feature:entrenamiento` | 175 | 3272 | `MIGRATE` | `P1` | 12 hex hardcodeados; 0 tokens `var(--*)` |
| 169 | `frontend/kronlearn-app/src/app/features/entrenamiento/detail/detail.page.html` | `feature:entrenamiento` | 25 | 748 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (2) L[3, 5]; `<button>` sin `type` L[21] |
| 170 | `frontend/kronlearn-app/src/app/features/entrenamiento/detail/detail.page.ts` | `feature:entrenamiento` | 59 | 1728 | `IMPROVE` | `P2` | sin `OnPush`; `console.*` en L[41]; sin `.spec.ts` |
| 171 | `frontend/kronlearn-app/src/app/features/entrenamiento/entremaniento.api.ts` | `feature:entrenamiento` | 63 | 1883 | `REFACTOR` | `P1` | acceso directo storage en L[30] (riesgo SSR) |
| 172 | `frontend/kronlearn-app/src/app/features/entrenamiento/flashcards/flashcards.page.ts` | `feature:entrenamiento` | 168 | 6212 | `REFACTOR` | `P1` | acceso directo storage en L[154, 156, 163, 166] (riesgo SSR); sin `.spec.ts` |
| 173 | `frontend/kronlearn-app/src/app/features/entrenamiento/list/list.page.css` | `feature:entrenamiento` | 95 | 1308 | `MIGRATE` | `P1` | 9 hex hardcodeados; 0 tokens `var(--*)` |
| 174 | `frontend/kronlearn-app/src/app/features/entrenamiento/list/list.page.html` | `feature:entrenamiento` | 21 | 625 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (4) L[3, 5, 6, 13]; 1 emojis (migrar a SVG) |
| 175 | `frontend/kronlearn-app/src/app/features/entrenamiento/list/list.page.ts` | `feature:entrenamiento` | 39 | 1320 | `IMPROVE` | `P2` | sin `OnPush`; `console.*` en L[21, 24, 25]; sin `.spec.ts` |
| 176 | `frontend/kronlearn-app/src/app/features/entrenamiento/models.ts` | `feature:entrenamiento` | 10 | 174 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 177 | `frontend/kronlearn-app/src/app/features/entrenamiento/routes.ts` | `feature:entrenamiento` | 10 | 450 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 178 | `frontend/kronlearn-app/src/app/features/errors/forbidden.page.ts` | `feature:errors` | 7 | 206 | `IMPROVE` | `P2` | sin `OnPush`; sin `.spec.ts` |
| 179 | `frontend/kronlearn-app/src/app/features/errors/not-found.page.css` | `feature:errors` | 41 | 742 | `MIGRATE` | `P1` | 7 hex hardcodeados; 0 tokens `var(--*)` |
| 180 | `frontend/kronlearn-app/src/app/features/errors/not-found.page.html` | `feature:errors` | 9 | 351 | `IMPROVE` | `P2` | `<button>` sin `type` L[7]; 1 emojis (migrar a SVG) |
| 181 | `frontend/kronlearn-app/src/app/features/errors/not-found.page.ts` | `feature:errors` | 34 | 893 | `REFACTOR` | `P1` | `any` (1) en L[15]; sin `OnPush`; sin `.spec.ts` |
| 182 | `frontend/kronlearn-app/src/app/features/evaluation/components/competency-matrix.component.ts` | `feature:evaluation` | 51 | 1702 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 183 | `frontend/kronlearn-app/src/app/features/evaluation/components/rubric-viewer.component.spec.ts` | `feature:evaluation` | 64 | 2448 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 184 | `frontend/kronlearn-app/src/app/features/evaluation/components/rubric-viewer.component.ts` | `feature:evaluation` | 131 | 4972 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 185 | `frontend/kronlearn-app/src/app/features/evaluation/evaluate/evaluate.page.css` | `feature:evaluation` | 582 | 11212 | `REFACTOR` | `P1` | hoja monolítica (582 líneas); 14 hex hardcodeados |
| 186 | `frontend/kronlearn-app/src/app/features/evaluation/evaluate/evaluate.page.html` | `feature:evaluation` | 134 | 5003 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (7) L[20, 29, 34, 51]; `<button>` sin `type` L[45]; 2 emojis (migrar a SVG) |
| 187 | `frontend/kronlearn-app/src/app/features/evaluation/evaluate/evaluate.page.ts` | `feature:evaluation` | 110 | 3545 | `REFACTOR` | `P1` | `any` (4) en L[66, 67, 69, 70]; `.subscribe()` sin cleanup en L[61]; sin `OnPush`; sin `.spec.ts` |
| 188 | `frontend/kronlearn-app/src/app/features/evaluation/evaluation.api.ts` | `feature:evaluation` | 50 | 1810 | `REFACTOR` | `P1` | `any` (3) en L[21, 25, 33] |
| 189 | `frontend/kronlearn-app/src/app/features/evaluation/generate-level/generate-level.page.css` | `feature:evaluation` | 340 | 6399 | `MIGRATE` | `P2` | 10 hex hardcodeados |
| 190 | `frontend/kronlearn-app/src/app/features/evaluation/generate-level/generate-level.page.html` | `feature:evaluation` | 61 | 1906 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (2) L[25, 49]; `<button>` sin `type` L[44]; 4 emojis (migrar a SVG) |
| 191 | `frontend/kronlearn-app/src/app/features/evaluation/generate-level/generate-level.page.ts` | `feature:evaluation` | 99 | 3416 | `REFACTOR` | `P1` | `any` (1) en L[26]; `.subscribe()` sin cleanup en L[52, 73, 81]; sin `OnPush`; `console.*` en L[74, 75, 86]; sin `.spec.ts` |
| 192 | `frontend/kronlearn-app/src/app/features/evaluation/routes.ts` | `feature:evaluation` | 21 | 603 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 193 | `frontend/kronlearn-app/src/app/features/gamification/gamification.api.ts` | `feature:gamification` | 59 | 1431 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 194 | `frontend/kronlearn-app/src/app/features/gamification/points/points.page.css` | `feature:gamification` | 74 | 957 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 195 | `frontend/kronlearn-app/src/app/features/gamification/points/points.page.html` | `feature:gamification` | 14 | 299 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[3] |
| 196 | `frontend/kronlearn-app/src/app/features/gamification/points/points.page.ts` | `feature:gamification` | 27 | 841 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[21]; sin `OnPush`; sin `.spec.ts` |
| 197 | `frontend/kronlearn-app/src/app/features/gamification/ranking/ranking.page.css` | `feature:gamification` | 94 | 1198 | `MIGRATE` | `P2` | 4 hex hardcodeados |
| 198 | `frontend/kronlearn-app/src/app/features/gamification/ranking/ranking.page.html` | `feature:gamification` | 70 | 2101 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (4) L[3, 10, 32, 55]; 3 emojis (migrar a SVG) |
| 199 | `frontend/kronlearn-app/src/app/features/gamification/ranking/ranking.page.ts` | `feature:gamification` | 34 | 1019 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[22]; sin `OnPush`; sin `.spec.ts` |
| 200 | `frontend/kronlearn-app/src/app/features/gamification/routes.ts` | `feature:gamification` | 20 | 558 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 201 | `frontend/kronlearn-app/src/app/features/landing/landing.page.ts` | `feature:landing` | 150 | 7008 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 202 | `frontend/kronlearn-app/src/app/features/mis-certificaciones/mis-certificaciones.page.css` | `feature:mis-certificaciones` | 633 | 11881 | `REFACTOR` | `P1` | hoja monolítica (633 líneas); 38 hex hardcodeados; 0 tokens `var(--*)` |
| 203 | `frontend/kronlearn-app/src/app/features/mis-certificaciones/mis-certificaciones.page.html` | `feature:mis-certificaciones` | 155 | 5644 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (16) L[23, 25, 31, 69]; `<button>` sin `type` L[13]; 12 emojis (migrar a SVG) |
| 204 | `frontend/kronlearn-app/src/app/features/mis-certificaciones/mis-certificaciones.page.ts` | `feature:mis-certificaciones` | 153 | 5467 | `REFACTOR` | `P1` | acceso directo storage en L[49] (riesgo SSR); `.subscribe()` sin cleanup en L[139]; sin `OnPush`; `console.*` en L[77, 120, 121]; sin `.spec.ts` |
| 205 | `frontend/kronlearn-app/src/app/features/notifications/inbox/inbox.page.css` | `feature:notifications` | 153 | 2176 | `MIGRATE` | `P1` | 15 hex hardcodeados; 0 tokens `var(--*)` |
| 206 | `frontend/kronlearn-app/src/app/features/notifications/inbox/inbox.page.html` | `feature:notifications` | 44 | 1431 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (8) L[10, 11, 14, 16]; `<button>` sin `type` L[36]; 5 emojis (migrar a SVG) |
| 207 | `frontend/kronlearn-app/src/app/features/notifications/inbox/inbox.page.ts` | `feature:notifications` | 51 | 1259 | `REFACTOR` | `P1` | `any` (1) en L[23]; `.subscribe()` sin cleanup en L[22, 35, 42]; sin `OnPush`; sin `.spec.ts` |
| 208 | `frontend/kronlearn-app/src/app/features/notifications/mark-all/mark-all.page.css` | `feature:notifications` | 53 | 646 | `MIGRATE` | `P2` | 1 hex hardcodeados |
| 209 | `frontend/kronlearn-app/src/app/features/notifications/mark-all/mark-all.page.html` | `feature:notifications` | 2 | 77 | `IMPROVE` | `P2` | `<button>` sin `type` L[2] |
| 210 | `frontend/kronlearn-app/src/app/features/notifications/mark-all/mark-all.page.ts` | `feature:notifications` | 19 | 479 | `REFACTOR` | `P1` | `.subscribe()` sin cleanup en L[17]; sin `OnPush`; sin `.spec.ts` |
| 211 | `frontend/kronlearn-app/src/app/features/notifications/models.ts` | `feature:notifications` | 41 | 1018 | `REFACTOR` | `P1` | `any` (1) en L[31] |
| 212 | `frontend/kronlearn-app/src/app/features/notifications/notifications.api.ts` | `feature:notifications` | 42 | 1095 | `REFACTOR` | `P1` | `any` (1) en L[38] |
| 213 | `frontend/kronlearn-app/src/app/features/notifications/routes.ts` | `feature:notifications` | 15 | 387 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 214 | `frontend/kronlearn-app/src/app/features/portfolio/public-portfolio.page.ts` | `feature:portfolio` | 83 | 3812 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 215 | `frontend/kronlearn-app/src/app/features/profile/detect/detect.page.css` | `feature:profile` | 242 | 5020 | `MIGRATE` | `P1` | 19 hex hardcodeados; 0 tokens `var(--*)` |
| 216 | `frontend/kronlearn-app/src/app/features/profile/detect/detect.page.html` | `feature:profile` | 57 | 1856 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (3) L[4, 26, 52]; `<button>` sin `type` L[27, 32, 37]; 3 emojis (migrar a SVG) |
| 217 | `frontend/kronlearn-app/src/app/features/profile/detect/detect.page.ts` | `feature:profile` | 71 | 2062 | `REFACTOR` | `P1` | acceso directo storage en L[26, 27, 62] (riesgo SSR); `.subscribe()` sin cleanup en L[60]; sin `OnPush`; `console.*` en L[66]; sin `.spec.ts` |
| 218 | `frontend/kronlearn-app/src/app/features/profile/finalize/finalize.page.css` | `feature:profile` | 461 | 8775 | `MIGRATE` | `P1` | 26 hex hardcodeados; 0 tokens `var(--*)` |
| 219 | `frontend/kronlearn-app/src/app/features/profile/finalize/finalize.page.html` | `feature:profile` | 121 | 5068 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[20]; `<button>` sin `type` L[113, 116]; 12 emojis (migrar a SVG) |
| 220 | `frontend/kronlearn-app/src/app/features/profile/finalize/finalize.page.ts` | `feature:profile` | 38 | 1057 | `REFACTOR` | `P1` | acceso directo storage en L[19, 24] (riesgo SSR); sin `OnPush`; sin `.spec.ts` |
| 221 | `frontend/kronlearn-app/src/app/features/profile/init/init.page.css` | `feature:profile` | 290 | 5521 | `MIGRATE` | `P2` | 7 hex hardcodeados |
| 222 | `frontend/kronlearn-app/src/app/features/profile/init/init.page.html` | `feature:profile` | 130 | 4448 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (9) L[23, 25, 32, 52]; 10 emojis (migrar a SVG) |
| 223 | `frontend/kronlearn-app/src/app/features/profile/init/init.page.ts` | `feature:profile` | 154 | 5595 | `REFACTOR` | `P1` | `any` (3) en L[99, 129, 138]; acceso directo storage en L[71, 76, 77, 91] (riesgo SSR); `.subscribe()` sin cleanup en L[87, 128]; sin `OnPush`; `console.*` en L[65, 80, 82]; sin `.spec.ts` |
| 224 | `frontend/kronlearn-app/src/app/features/profile/models.ts` | `feature:profile` | 50 | 900 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 225 | `frontend/kronlearn-app/src/app/features/profile/profile.api.ts` | `feature:profile` | 62 | 1965 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 226 | `frontend/kronlearn-app/src/app/features/profile/routes.ts` | `feature:profile` | 15 | 480 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 227 | `frontend/kronlearn-app/src/app/features/public-verify/public-verify.page.ts` | `feature:public-verify` | 132 | 4267 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 228 | `frontend/kronlearn-app/src/app/features/settings/privacy-settings.page.ts` | `feature:settings` | 193 | 6720 | `IMPROVE` | `P2` | sin `.spec.ts` |
| 229 | `frontend/kronlearn-app/src/app/shared/components/fatigue-modal/fatigue-modal.component.css` | `shared` | 85 | 1385 | `MIGRATE` | `P1` | 9 hex hardcodeados; 0 tokens `var(--*)` |
| 230 | `frontend/kronlearn-app/src/app/shared/components/fatigue-modal/fatigue-modal.component.html` | `shared` | 15 | 480 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[1]; `<button>` sin `type` L[11, 12]; 1 emojis (migrar a SVG) |
| 231 | `frontend/kronlearn-app/src/app/shared/components/fatigue-modal/fatigue-modal.component.ts` | `shared` | 67 | 2001 | `REFACTOR` | `P1` | `any` (2) en L[18, 27]; sin `OnPush`; sin `.spec.ts` |
| 232 | `frontend/kronlearn-app/src/app/shared/components/loader.component.ts` | `shared` | 9 | 257 | `IMPROVE` | `P2` | sin `OnPush`; sin `.spec.ts` |
| 233 | `frontend/kronlearn-app/src/app/shared/components/motivational-modal/motivational-modal.component.css` | `shared` | 105 | 1710 | `MIGRATE` | `P1` | 9 hex hardcodeados; 0 tokens `var(--*)` |
| 234 | `frontend/kronlearn-app/src/app/shared/components/motivational-modal/motivational-modal.component.html` | `shared` | 21 | 600 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (4) L[1, 8, 12, 13]; `<button>` sin `type` L[3]; 2 emojis (migrar a SVG) |
| 235 | `frontend/kronlearn-app/src/app/shared/components/motivational-modal/motivational-modal.component.ts` | `shared` | 61 | 1646 | `REFACTOR` | `P1` | `any` (2) en L[17, 18]; sin `OnPush`; sin `.spec.ts` |
| 236 | `frontend/kronlearn-app/src/app/shared/components/toast-global/toast-global.component.css` | `shared` | 36 | 670 | `MIGRATE` | `P1` | 6 hex hardcodeados; 0 tokens `var(--*)` |
| 237 | `frontend/kronlearn-app/src/app/shared/components/toast-global/toast-global.component.html` | `shared` | 3 | 100 | `MIGRATE` | `P2` | `*ngIf/*ngFor` legado (1) L[1] |
| 238 | `frontend/kronlearn-app/src/app/shared/components/toast-global/toast-global.component.ts` | `shared` | 14 | 420 | `IMPROVE` | `P2` | sin `OnPush`; sin `.spec.ts` |
| 239 | `frontend/kronlearn-app/src/app/shared/models/common.ts` | `shared` | 2 | 173 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 240 | `frontend/kronlearn-app/src/app/shared/services/fatigue-monitor.service.ts` | `shared` | 86 | 2881 | `REFACTOR` | `P1` | `any` (1) en L[17]; `.subscribe()` sin cleanup en L[73]; `console.*` en L[30, 42, 76] |
| 241 | `frontend/kronlearn-app/src/app/shared/services/toast.service.ts` | `shared` | 31 | 654 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 242 | `frontend/kronlearn-app/src/app/utils/storage.ts` | `shared/utils` | 46 | 1358 | `REFACTOR` | `P1` | `any` (2) en L[6, 24]; acceso directo storage en L[3, 7, 12, 17] (riesgo SSR) |
| 243 | `frontend/kronlearn-app/src/environments/environment.demo.ts` | `config/env` | 38 | 1557 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 244 | `frontend/kronlearn-app/src/environments/environment.prod.ts` | `config/env` | 36 | 1553 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 245 | `frontend/kronlearn-app/src/environments/environment.ts` | `config/env` | 36 | 1474 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 246 | `frontend/kronlearn-app/src/index.html` | `root/meta` | 22 | 1262 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 247 | `frontend/kronlearn-app/src/main.server.ts` | `root/meta` | 8 | 292 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 248 | `frontend/kronlearn-app/src/main.ts` | `root/meta` | 6 | 232 | `IMPROVE` | `P2` | `console.*` en L[6] |
| 249 | `frontend/kronlearn-app/src/polyfills.ts` | `root/meta` | 1 | 18 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 250 | `frontend/kronlearn-app/src/server.ts` | `root/meta` | 68 | 1563 | `IMPROVE` | `P2` | `console.*` en L[61] |
| 251 | `frontend/kronlearn-app/src/styles.css` | `root/meta` | 146 | 2967 | `MIGRATE` | `P2` | 2 hex hardcodeados |
| 252 | `frontend/kronlearn-app/tsconfig.app.json` | `config/build` | 17 | 447 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 253 | `frontend/kronlearn-app/tsconfig.json` | `config/build` | 34 | 992 | `IMPROVE` | `P1` | Faltan `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `useUnknownInCatchVariables` |
| 254 | `frontend/kronlearn-app/tsconfig.spec.json` | `config/build` | 14 | 408 | `KEEP` | `P3` | Sin deuda crítica detectada en inspección estática |
| 255 | `frontend/package-lock.json` | `config/build` | 6 | 102 | `REMOVE` | `P1` | Archivo residual/huérfano (macOS AppleDouble o lockfile vacío fuera de kronlearn-app) |
