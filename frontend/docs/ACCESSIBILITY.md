# ACCESSIBILITY — Plan de Cumplimiento WCAG 2.2 Nivel AA e i18n

> **Objetivo verificable:** WCAG 2.2 AA (Lighthouse Accessibility = 100, cero violaciones `critical`/`serious` en `axe-core`).

---

## 1. Brechas Detectadas en la Auditoría (Evidencia Real)

| Hallazgo | Evidencia en Código | Impacto WCAG 2.2 | Prioridad |
|---|---|---|---|
| Elementos no interactivos con `(click)` | `topbar.component.html:90` (`div.burger-overlay`), `feedback-modal.component.html:1-2` | 2.1.1 Teclado / 4.1.2 Nombre, Rol, Valor | `P1` |
| `<button>` sin atributo `type` | **24 archivos HTML** (riesgo de submit accidental en formularios) | 3.2.2 Al recibir entrada | `P2` |
| Contraste insuficiente en colores hardcodeados | 40 de 45 CSS con hex fijos que no cambian en `[data-theme="light"]` | 1.4.3 Contraste (Mínimo ≥ 4.5:1) | `P1` |
| Modales y drawers sin trampa de foco ni retorno de foco | `topbar.component.html` (menú móvil y modal notificaciones), `fatigue-modal`, `motivational-modal`, `feedback-modal` | 2.4.3 Orden de foco / 2.1.2 Sin trampa de teclado | `P1` |
| Uso masivo de emojis sin semántica accesible | **63 archivos** con emojis Unicode leídos literalmente por lectores de pantalla | 1.1.1 Contenido no textual | `P2` |
| Textos de UI hardcodeados en español | Sin capas de extracción i18n (`@angular/localize` o diccionario tipado) | Preparación i18n | `P2` |

---

## 2. Estándares Obligatorios de Implementación

1. **HTML Semántico y Landmarks:** `<header>`, `<nav aria-label="...">`, `<main id="main-content">`, `<footer>`, jerarquía única de `<h1>` por vista y skip-link `.kl-skip-link` (ya presente en `styles.css:48`).
2. **Angular CDK A11y (`@angular/cdk/a11y`, `@angular/cdk/dialog`):**
   - Todos los modales y drawers usan `cdkTrapFocus`, cierre con `Escape`, `aria-modal="true"`, `role="dialog"` y restauración del foco al elemento disparador.
3. **Teclado y Foco Visible:**
   - Todo control interactivo operable con `Tab`, `Shift+Tab`, `Enter`, `Space`, `Escape` y flechas en tabs/listas.
   - Anillo de foco visible (`--focus-ring`, contraste ≥ 3:1) nunca eliminado con `outline: none` sin reemplazo visible.
   - Tamaño mínimo de objetivo táctil **≥ 24×24 px** (ideal 44×44 px, WCAG 2.2 SC 2.5.8).
4. **Formularios y Live Regions:**
   - Labels explícitos `<label for="...">`, `aria-invalid`, `aria-describedby` hacia errores y `aria-live="polite"` en toasts y estados de carga/IA.
5. **Movimiento Reducido y Zoom:**
   - Respetar `@media (prefers-reduced-motion: reduce)` (ya base en `styles.css:95`) y soportar zoom al 200% sin scroll horizontal en 320px–1440px.
6. **Rutas Gamificadas Accesibles:** Toda visualización de nodos (`kl-learning-path`) expone una lista ordenada semántica `<ol>` navegable por teclado y lector de pantalla.

---

## 3. Arquitectura de Internacionalización (i18n)

- **Separación estricta:** Distinguir `uiLocale` (idioma de la interfaz: `es`, `en`, extensible a RTL `dir="rtl"`) de `contentLanguage` (idioma del curso/lección generado por IA).
- **Estrategia:** Migrar gradualmente cadenas literales a claves estructuradas (`@angular/localize` en compilación o servicio de mensajes tipado con Signals), usando `Intl.DateTimeFormat` e `Intl.NumberFormat` para formatos regionales y evitando contenedores de ancho fijo que rompan ante expansión de texto (+35%).
