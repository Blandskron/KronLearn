# ADR-002 — KronLearn Adaptive Design System (Tokens 3-Tier) y Biblioteca SVG Propia

- **Estado:** Propuesto (Fase 0 — pendiente de aprobación para Ciclos 2–3)
- **Fecha:** 2026-12-02
- **Contexto:** 40 de 45 hojas CSS hardcodean colores hex, 23 CSS no usan ningún token `var(--*)`, `dashboard.page.css` tiene 2,330 líneas y 63 archivos dependen de emojis Unicode. Esto rompió la consistencia entre `/`, `/login`, `/register`, `/profile/init` y el cambio de tema claro/oscuro.

## Decisión
1. Adoptar **KronLearn Adaptive Design System** basado en **CSS Custom Properties de 3 niveles** (Primitive → Semantic → Component, alineado a DTCG) sin introducir frameworks CSS pesados ni dependencias externas opinadas.
2. Organizar únicamente la librería visual reutilizable (`src/app/design-system/`) bajo **Atomic Design** (`atoms`, `molecules`, `organisms`, `templates`), manteniendo las páginas dentro de cada dominio (`features/`).
3. Sustituir gradualmente los emojis Unicode por **KronLearn Illustration System**: biblioteca SVG original en `public/assets/{icons,illustrations,mascot}/`, optimizada con SVGO, sanitizada estáticamente (sin `<script>` ni handlers) y renderizada mediante `KlIconComponent` sin deshabilitar la sanitización de Angular.

## Consecuencias
- **Positivas:** Coherencia visual garantizada en temas `light`, `dark` y `system`; reducción drástica del CSS duplicado (objetivo <15 KB por vista); accesibilidad WCAG 2.2 AA verificable por contraste de tokens.
- **Riesgos:** Esfuerzo de migración en 40 hojas CSS heredadas; se mitiga ejecutando migración incremental vista por vista (Ciclos 2–7) manteniendo compatibilidad con aliases de tokens actuales.
