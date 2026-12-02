# ATOMIC_DESIGN — Arquitectura de Componentes del Design System

> **Principio rector:** Atomic Design organiza **exclusivamente** `src/app/design-system/` (primitivas y patrones visuales reutilizables). Las páginas reales viven en `src/app/features/<dominio>/` y consumen el Design System.

---

## 1. Taxonomía de Componentes

### Atoms (`src/app/design-system/atoms/`)
| Componente | Selector | Estado Actual | Variantes / Estados | A11y Obligatoria |
|---|---|---|---|---|
| **Button** | `kl-button` | `CREATE` | `primary`, `secondary`, `ghost`, `danger`, `sm/md/lg`, `loading`, `disabled` | `type="button"` por defecto, `aria-busy` en loading, foco visible |
| **Icon** | `kl-icon` | `CREATE` | `16/20/24/32/64px`, `decorative` vs `informative` | `aria-hidden="true"` si decorativo; `role="img"` + `aria-label` si informativo |
| **Input** | `kl-input` | `CREATE` | `text`, `email`, `number`, `invalid`, `disabled`, `readonly` | `aria-invalid`, `aria-describedby` enlazado a error/ayuda |
| **Checkbox / Radio / Switch** | `kl-checkbox`, `kl-radio`, `kl-switch` | `CREATE` | `checked`, `indeterminate`, `disabled` | `role="switch"` + `aria-checked`, teclado Space/Enter |
| **Badge** | `kl-badge` | `IMPROVE` (existe `badge.component.ts`) | `brand`, `success`, `ai`, `gold`, `coral`, `danger`, `neutral` | Contraste ≥ 4.5:1 en Light y Dark |
| **Avatar** | `kl-avatar` | `CREATE` | Imagen (`NgOptimizedImage`) o iniciales, `sm/md/lg` | `alt` descriptivo o `aria-hidden` si acompaña nombre |
| **Spinner / Skeleton** | `kl-spinner`, `kl-skeleton` | `CREATE` (reemplaza `loader.component.ts`) | `inline`, `overlay`, `text`, `card`, `circle` | `role="status"`, `aria-live="polite"`, respeta `prefers-reduced-motion` |
| **Progress Bar** | `kl-progress-bar` | `IMPROVE` (existe `progress-tracker.component.ts`) | `determinate`, `indeterminate`, `tone` | `role="progressbar"`, `aria-valuenow/min/max`, sin porcentajes inventados |
| **Typography / Divider / Link** | `kl-text`, `kl-divider`, `kl-link` | `CREATE` | Escala tipográfica semántica, enlace interno/externo | `rel="noopener noreferrer"` automático en enlaces externos |

### Molecules (`src/app/design-system/molecules/`)
- `kl-form-field`: Label + control + hint + mensaje de error (`aria-live="polite"`).
- `kl-password-field`: Input contraseña + botón accesible mostrar/ocultar (`aria-pressed`).
- `kl-search-box`: Input búsqueda + clear button + debounce Signal/RxJS.
- `kl-course-progress`: Barra + contador de módulos completados + estado.
- `kl-achievement-item`: Insignia SVG (`128x128` escalada) + título + criterio desbloqueo.
- `kl-notification-item`: Estado leído/no leído + timestamp relativo + acción.
- `kl-learning-stat`: Métrica real + icono SVG + etiqueta semántica (Bento).
- `kl-breadcrumb`: Navegación jerárquica (`nav[aria-label="Breadcrumb"]` + `aria-current="page"`).
- `kl-subject-selector`: Selector libre + sugerencias dinámicas para cualquier disciplina.
- `kl-state-view`: **IMPROVE** (ya existe `state-view.component.ts`) — cubrir los 12 estados oficiales (`loading`, `empty`, `error`, `success`, `disabled`, `offline`, `pending`, `partial`, `ai-generating`, `retry`, `unauthorized`, `forbidden`).

### Organisms (`src/app/design-system/organisms/`)
- `kl-header` & `kl-sidebar` & `kl-footer`: Reemplazan `topbar.component.*` (582 líneas CSS) con CDK FocusTrap en menú móvil.
- `kl-bento-card`: **KEEP/IMPROVE** (ya existe `bento-card.component.ts`).
- `kl-course-card`: Tarjeta universal de curso con progreso, nivel y acción.
- `kl-learning-path`: Ruta visual gamificada por nodos + alternativa accesible de lista estructurada.
- `kl-lesson-navigation`: Navegación anterior/siguiente + índice lateral + progreso.
- `kl-evaluation-panel`: Presentación de preguntas, rúbrica (`rubric-viewer.component.ts`) y feedback.
- `kl-achievement-gallery`: Galería filtrable de insignias y hitos reales.
- `kl-ai-course-generator`: Formulario + estado real por etapas de generación IA (basado en `ai-course-generator.component.ts`).
- `kl-certificate-preview`: Vista previa segura + descarga PDF + QR verificación.

### Templates (`src/app/design-system/templates/`)
1. `kl-public-layout`: Header público + `<main>` + Footer completo (`/`, `/verify`, `/u/:handle`).
2. `kl-auth-layout`: Topbar mínimo (`KRONLEARN`, toggle tema, volver a `/`) + contenedor centrado o split (`/login`, `/register`, `/forgot-password`).
3. `kl-student-layout`: Header + Sidebar responsive + `<main>` (`/dashboard`, `/courses`, `/achievements`, `/profile`).
4. `kl-learning-layout`: Modo enfoque sin distracciones para aula virtual, lecciones y sandbox.
5. `kl-evaluation-layout`: Layout limpio de examen/rúbrica con temporizador/progreso opcional y recuperación.
6. `kl-admin-layout`: Consola administrativa y estudio de autoría curricular.

---

## 2. Contrato de Calidad y Catálogo Visual

- Todo componente del Design System declara: API Signal (`input`/`output`/`model`), `ChangeDetectionStrategy.OnPush`, tokens consumidos, reglas WCAG 2.2 AA, pruebas unitarias (Vitest) y ejemplos de uso.
- **Catálogo Visual (Ciclo 3):** Evaluar **Storybook 8/9 para Angular** (`@storybook/angular` + `@storybook/addon-a11y`) si mantiene compatibilidad limpia con Angular 21+; como alternativa liviana sin sobrecarga de dependencias, mantener una ruta interna `/design-system` (solo en modo `development`) con documentación interactiva de cada átomo/molécula/organismo.
