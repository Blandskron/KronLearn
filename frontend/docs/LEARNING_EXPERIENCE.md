# LEARNING_EXPERIENCE — Experiencia Educativa, Gamificación y Renderizado IA

> Cubre el rediseño integral de las vistas del estudiante (Ciclos 5–7), el sistema seguro de renderizado multidisciplinario y la gamificación responsable.

---

## 1. Rediseño de Recorridos Críticos del Producto

| Dominio / Vistas | Estado Actual (Auditado) | Evolución Planificada |
|---|---|---|
| **Autenticación (`/login`, `/register`, `/forgot-password`)** | Login/Register ya alineados a tokens base y enlace `/`; falta `kl-auth-layout`, validación accesible con `kl-form-field`, lazy loading en `app.routes.ts` y vista de recuperación de contraseña (pendiente contrato backend). | Template `AuthLayout`, formularios estrictamente tipados, cero borrado de `kronlearn.theme`. |
| **Onboarding (`/profile/init`, `detect`, `finalize`)** | `init` y `finalize` tienen CSS extensos (`461` líneas en `finalize.page.css`) y emojis; `detect.page.css` aún usa hex fijos. | Flujo guiado en 3 pasos con `kroni-welcome.svg`, barra de pasos real (`Paso 1 de 3`) y estado recuperable. |
| **Dashboard (`/dashboard`)** | Monolito crítico: `dashboard.page.ts` (`470` líneas), `.html` (`439` líneas), `.css` (`2,330` líneas / 44.4 KB), `Chart.js` carga en chunk `273.83 kB` sin `@defer`. | Descomponer en Bento Grid (`DashboardOverview`, `ContinueLearning`, `DailyGoal`, `CourseGrid`, `ProgressChart` bajo `@defer (on viewport)`). |
| **Cursos y Rutas (`/cursos/*`, `/courses`)** | Mezcla de contratos legados (`/certificaciones`) y rutas modernas (`/levels/me`); falta ruta visual de nodos gamificada. | `kl-learning-path` (nodos visuales + vista lista accesible) conectado a `/levels/me` + `kl-ai-course-generator`. |
| **Aula Virtual y Lecciones (`/cursos/workspace`, `/entrenamiento/*`)** | `lesson-renderer.component.ts` ya usa AST seguro (`OnPush`, sin `innerHTML`); `interactive-sandbox.component.ts` y `flashcards.page.ts` son base sólida. | Layout de enfoque `LearningLayout`, barra de progreso real, glosario lateral, flashcards SM-2 y renderizado multidisciplinario extensible. |
| **Evaluaciones y Rúbricas (`/evaluation/*`)** | `evaluate.page.css` (`582` líneas) y `evaluate.page.ts` (4 `any`, sin `OnPush`); `rubric-viewer.component.ts` ya es moderno y testeado. | `EvaluationLayout` limpio, feedback constructivo con `kroni-encouraging.svg`, cero confianza en el cliente para puntajes. |
| **Certificados y Verificación (`/mis-certificaciones`, `/certificates/*`, `/verify`)** | `mis-certificaciones.page.css` (`633` líneas); `preview.page.ts:67` usa `bypassSecurityTrustResourceUrl` sin validar MIME. | Consolidar en `features/certificates/`, validar `application/pdf`, compartir en portafolio `/u/:handle` y QR público. |
| **Administración y Autoría (`/admin`, `/curriculum/*`)** | `admin-console.page.ts` (`355` líneas) + `course-authoring-studio.component.ts`. | `AdminLayout`, tablas accesibles, revisión editorial de cursos y auditoría de publicaciones. |

---

## 2. Catálogo Obligatorio de 12 Estados de Interfaz (`kl-state-view`)

Toda vista que consuma APIs o procesos IA debe implementar explícitamente:
1. `loading` (Skeletons / Spinner con `aria-live="polite"`)
2. `empty` (Ilustración SVG + CTA claro)
3. `error` (Mensaje comprensible + acción de recuperación)
4. `success` (Confirmación accesible)
5. `disabled` (Explicación de requisito previo)
6. `offline` (Detección `navigator.onLine` + `kroni-offline.svg`)
7. `pending` (Operación en cola real)
8. `partial` (Contenido parcial cuando un microservicio falla sin romper toda la vista)
9. `ai-generating` (Etapas reales devueltas por backend + `kroni-thinking.svg` — **prohibido simular porcentajes**)
10. `retry` (Botón de reintento con backoff)
11. `unauthorized` (Redirección limpia a `/login` preservando `returnUrl`)
12. `forbidden` (Vista `/forbidden` explicando permisos sin exponer detalles internos)

---

## 3. Sistema Seguro de Renderizado de Contenido IA (`Content Rendering System`)

Extender `lesson-renderer.component.ts` (ya libre de `innerHTML`) hacia un **AST tipado extensible** por bloque (`Discriminated Union`):
- Bloques actuales: `heading`, `paragraph`, `list`, `code`.
- Bloques planificados (Ciclo 6, carga diferida con `@defer`):
  - `math` (ecuaciones KaTeX renderizadas vía API segura o MathML sin `innerHTML` crudo).
  - `code` (resaltado de sintaxis seguro con tokens tipados + botón copiar accesible).
  - `table` (tablas semánticas con `<th scope="col">` y scroll responsive).
  - `diagram` (diagramas declarativos sanitizados).
  - `callout` (nota, advertencia, pista pedagógica, fuente/referencia bibliográfica).
  - `quiz-inline` (micro-ejercicio interactivo formativo).
- **Transparencia y verificación:** Todo bloque generado por IA muestra `AiDisclosureBadgeComponent` y soporte para referencias/fuentes verificables cuando el backend las provea.

---

## 4. Gamificación Responsable

- Subordinada al dominio real (las puntuaciones, rachas, niveles y certificados provienen exclusivamente de `gamification`, `levels` y `certificates` en backend).
- Cero penalizaciones punitivas o patrones manipulativos ("dark patterns"); recordatorios de bienestar y pausas cognitivas mediante `FatigueModalComponent`.
- Alternativa textual/tabulada obligatoria para toda visualización gamificada de rutas y progreso.
