# PERFORMANCE — Línea Base de Rendimiento, Budgets y Core Web Vitals

> **Principio:** Diferenciar estrictamente **mediciones observadas de laboratorio/build** de **datos de campo (CrUX p75)** aún no recolectados en producción.

---

## 1. Línea Base Medida (Build Producción Actual — 2026-12-02)

Evidencia directa de `ng build --configuration production`:
- **Bundle inicial total:** `477.73 kB` raw · **`132.09 kB`** transfer estimado.
- **Chunk lazy más pesado:** `dashboard-page` = **`273.83 kB` raw / `75.05 kB` transfer** (arrastra `chart.js` en la carga inicial del dashboard).
- **Hoja CSS más pesada:** `dashboard.page.css` = **`44.41 kB`** (`2,330` líneas).
- **Rutas eager innecesarias:** `LoginPage` y `RegisterPage` importadas de forma eager en `app.routes.ts:8-9`.
- **Change Detection:** Solo `22 / 63` componentes (`34.9%`) usan `OnPush`; `zone.js` activo; `0` vistas con `@defer`.
- **Budgets actuales en `angular.json:42-53`:** Demasiado laxos (`initial`: `2MB` warn / `5MB` error; `anyComponentStyle`: `50kB` warn / `100kB` error), lo que permitió que `dashboard.page.css` creciera hasta `44.4 kB` sin alertar.

---

## 2. Presupuestos de Rendimiento Objetivo (Ciclos 1–8)

| Métrica / Budget | Línea Base Actual | Objetivo Ciclo 1–4 | Objetivo Release (Ciclo 8–9) |
|---|---|---|---|
| **Initial Bundle (raw / transfer)** | `477.7 kB` / `132.1 kB` | ≤ `400 kB` / `115 kB` | **≤ `300 kB` raw / `95 kB` transfer** (al retirar `zone.js` y lazy-load auth) |
| **`anyComponentStyle`** | `44.4 kB` (`dashboard`) | ≤ `12 kB` warn / `20 kB` error | **≤ `8 kB` warn / `12 kB` error** |
| **Chunk `dashboard-page`** | `273.8 kB` raw | ≤ `120 kB` (diferir `chart.js` con `@defer`) | **≤ `90 kB` raw** |
| **Lighthouse Performance (Lab)** | Pendiente medición CI | ≥ 85 | **≥ 90** |
| **Lighthouse Accessibility / Best Practices / SEO** | Pendiente medición CI | ≥ 95 | **100 / 100 / 100** (SEO en rutas públicas) |
| **LCP (Lab & Campo p75)** | Sin datos de campo | ≤ 2.5s (Lab) | **≤ 2.5s** |
| **INP (Lab & Campo p75)** | Sin datos de campo | ≤ 200ms (Lab) | **≤ 200ms** |
| **CLS (Lab & Campo p75)** | Sin datos de campo | ≤ 0.1 (Lab) | **≤ 0.1** |

---

## 3. Plan de Optimización Concreto

1. **Diferir gráficas y módulos pesados (`@defer (on viewport)`):** Aislar `Chart.js` en `DashboardProgressChartComponent` y el sandbox interactivo en chunks diferidos.
2. **Lazy-loading completo:** Convertir `LoginPage` y `RegisterPage` en `loadComponent` en `app.routes.ts`.
3. **Zoneless + 100% `OnPush`:** Eliminar `zone.js` (~35 kB raw) y ciclos innecesarios de change detection.
4. **Higiene CSS:** Descomponer `dashboard.page.css` (`2,330` líneas → módulos <150 líneas) y consolidar estilos comunes en `styles/tokens/`.
5. **Fuentes e Imágenes:** Self-host `Nunito Sans`, `Inter` y `JetBrains Mono` en `woff2` con `font-display: swap`; aplicar `NgOptimizedImage` con `priority` en el recurso LCP del Hero; optimizar todos los SVG con SVGO.
6. **Limpieza de Memory Leaks:** Aplicar `takeUntilDestroyed()` en los 24 archivos con `.subscribe()` sin limpieza y revocar `URL.createObjectURL` en `DestroyRef`.
7. **Medición Continua:** Integrar **Lighthouse CI** en GitHub Actions (rutas `/`, `/verify`, `/login`) y telemetría `web-vitals` opcional para p75 de campo cuando exista tráfico real.
