# Frontend Evolution Roadmap (`frontend/docs/ROADMAP.md`)

## Línea Base (Ciclo 0 — Completado)
- Angular `20.3.0`, 96 archivos TS, `strict: true`, 44 componentes (`0` con `OnPush` inicial), `Nunito` + `unpkg.com/lucide`, `styles.css` solo en modo claro.

## Ciclos de Evolución
- [x] **Ciclo 0**: Auditoría de arquitectura, rutas, dependencias y contratos.
- [x] **Ciclo 1**: Limpieza de `index.html` (eliminado CDN externo de Lucide, tipografías Plus Jakarta Sans / Inter / Source Serif 4 / JetBrains Mono) y `ThemeService` (`dark` por defecto, `light`, `system`).
- [x] **Ciclo 2**: `KronLearn Design System` (`tokens.css` + `kl-bento-card`, `kl-badge`, `kl-state-view`, `kl-ai-badge` con `OnPush`).
- [x] **Ciclo 3**: Integración de selector de tema y acceso a `/settings/privacy` y `/verify` público en rutas/navegación.
- [x] **Ciclo 4**: Rediseño Adaptive Bento Grid inicial de `DashboardPage` e integración de `AiCourseGeneratorComponent` (`kl-ai-course-generator`).
- [x] **Ciclo 5**: Aula Virtual Content-First (`CourseWorkspacePage`, `LessonRendererComponent` seguro sin `innerHTML`, `ProgressTrackerComponent` y Focus Mode).
- [x] **Ciclo 6**: Evaluaciones, `RubricViewerComponent`, `CompetencyMatrixComponent` y apelación humana (GDPR Art. 22).
- [x] **Ciclo 7**: `CertificateWallet` y vista previa enriquecida de certificados.
- [x] **Ciclo 8**: Consola de Administración (`curriculum`, supervisión de IA y configuración de proveedores).
- [x] **Ciclo 9**: Auditoría Lighthouse (`>= 95` Perf, `100` A11y/BP/SEO) y pruebas de contraste WCAG 2.2 AA.
- [x] **Ciclo 10**: Suite E2E Playwright + pruebas unitarias ampliadas de componentes.
