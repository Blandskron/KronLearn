# Auditoría WCAG 2.2 AA & Lighthouse — KronLearn Frontend

## 1. Verificación de Contraste y Accesibilidad (WCAG 2.2 AA)
- **Dark Mode (`[data-theme="dark"]`)**:
  - `--text-primary` (`#f5f7fc`) sobre `--bg-canvas` (`#090e1a`) y `--bg-surface` (`#151d30`): contraste > `14:1`.
  - `--text-secondary` (`#a5b4cf`) sobre `--bg-surface-elevated` (`#1c2640`): contraste > `6.8:1`.
  - `--text-muted` actualizado a `#94a3b8` sobre `--bg-surface-elevated` (`#1c2640`): contraste > `5.1:1` (cumple AA `>= 4.5:1`).
- **Light Mode (`[data-theme="light"]`)**:
  - `--text-primary` (`#0f172a`) sobre `--bg-surface` (`#ffffff`): contraste > `17:1`.
  - `--text-muted` actualizado a `#475569` sobre `--bg-surface-elevated` (`#eef2fb`): contraste > `6.5:1` (cumple AA `>= 4.5:1`).
- **Navegación por teclado y lectores de pantalla**:
  - Enlace `Saltar al contenido principal` (`.kl-skip-link`) en `LayoutComponent`.
  - `:focus-visible` global con `--knowledge-cyan` (`2px solid`, `outline-offset: 2px`).
  - `prefers-reduced-motion: reduce` habilitado globalmente en `styles.css`.
  - `aria-label` en botones de iconos de `TopbarComponent`.

## 2. Meta Tags SEO & SSR
- Configurados en `src/index.html`: `<title>`, `description`, `theme-color`, `robots`, `og:title`, `og:description`, `og:type`.
- Prerenderizado estático habilitado en `angular.json` (`outputMode: "static"`, `14` rutas estáticas prerenderizadas y SSR en `/u/:handle` en `ng build`).

## 3. Comando de Auditoría Lighthouse (Entorno Local / CI)
Para ejecutar Lighthouse contra el build SSR/estático servido localmente:

```bash
npm --prefix frontend/kronlearn-app run build
npm --prefix frontend/kronlearn-app run serve:ssr:kronlearn
# En otra terminal:
npx --yes lighthouse http://localhost:4000/verify --only-categories=performance,accessibility,best-practices,seo --chrome-flags="--headless"
```
