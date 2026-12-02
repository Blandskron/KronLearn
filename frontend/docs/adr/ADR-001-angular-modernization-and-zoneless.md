# ADR-001 — Actualización Controlada de Angular, Zoneless y Migración a Vitest

- **Estado:** Propuesto (Fase 0 — pendiente de aprobación para Ciclo 1)
- **Fecha:** 2026-12-02
- **Contexto:** `frontend/kronlearn-app` corre Angular `20.3.0`, TypeScript `5.9.2`, `zone.js` `0.15.1` y Karma/Jasmine. `npm audit` reporta **55 vulnerabilidades** (incluyendo `critical` en `@angular/ssr` y `high` en `@angular/*`), solo `34.9%` de los componentes usan `OnPush` y Karma está deprecado.

## Decisión
1. **Paso 1A (Ciclo 1 — Inmediato):** Actualizar toda la familia `@angular/*`, `@angular/cdk`, `@angular/ssr`, `@angular/build` y `@angular/cli` a la última versión parcheada de **20.3.x** o **21.x** (compatible con TypeScript `5.9.x` y Node `22/24` LTS), y alinear `Dockerfile` a `node:22-alpine`.
2. **Paso 1B (Ciclo 1):** Migrar el runner de pruebas unitarias de **Karma/Jasmine** a **Vitest** vía `@angular/build:unit-test`, e incorporar **ESLint 9 + `angular-eslint`** y **`@playwright/test`**.
3. **Paso 1C (Ciclo 1–2):** Completar `OnPush` + Signals + `SafeStorageService` en el 100% de componentes y habilitar `provideZonelessChangeDetection()` removiendo `zone.js` una vez validado con E2E.
4. **Paso 2 (Futuro — post-Ciclo 8):** Evaluar salto a Angular `22.x` + TypeScript `6.0.x` cuando toda la suite Vitest + Playwright esté verde.

## Consecuencias
- **Positivas:** Elimina vulnerabilidades críticas/altas de inmediato, reduce bundle inicial al retirar `zone.js`, acelera tests unitarios >5x con Vitest y mejora INP.
- **Riesgos:** Componentes heredados sin `OnPush` pueden no refrescar la vista en modo Zoneless; se mitiga exigiendo 100% Signals/`OnPush` antes de desactivar `zone.js`.
- **Rollback:** Mantener `zone.js` como polyfill reversible hasta pasar smoke tests E2E completos.
