# Accesibilidad (`ACCESSIBILITY.md`)

Estándar objetivo: **WCAG 2.2 Nivel AA**.

1. **Contraste**: Combinaciones de texto sobre `--kron-midnight` (`#090E1A`), `--deep-slate` (`#151D30`) y `--learning-white` (`#F5F7FC`) diseñadas para `>= 4.5:1` en texto normal y `>= 3:1` en elementos UI.
2. **Navegación por teclado y foco visible**: `:focus-visible` con anillo `--kron-indigo` / `--knowledge-cyan` de `2px` en todos los controles interactivos.
3. **Movimiento reducido**: `@media (prefers-reduced-motion: reduce)` desactiva animaciones y transiciones prolongadas.
4. **Semántica ARIA**: `aria-live="polite"` en estados de carga/error (`kl-state-view`), `role="status"` en notificaciones de tema y etiquetas explícitas en formularios.
