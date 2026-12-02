# Quality Gates — `kronlearn-frontend`

> Criterios de aceptación obligatorios por ciclo y para cada cambio en `frontend/kronlearn-app`. Ningún ciclo se considera cerrado si falla cualquiera de estos controles.

---

## 1. Gates Activos Hoy (Línea Base Verificada)

1. **Compilación Producción + SSR:** `npm --prefix frontend/kronlearn-app run build` finaliza con `exit code 0` y sin `ReferenceError` de SSR.
2. **Cero secretos en cliente:** `environment*.ts` no contiene `apiKeys` ni credenciales internas.
3. **Resiliencia de sesión:** `AuthGuard`, `AdminGuard` y `errorInterceptor` redirigen a `/login` en `401` y nunca destruyen sesión en `404`.
4. **Transparencia de IA:** Cero menciones a topología interna o nombres de agentes en UI/contratos públicos.
5. **Cumplimiento KronForge:** `npx --yes kronforge validate .` en estado `PASS` (`0` errores, `0` advertencias).

```bash
npm --prefix frontend/kronlearn-app run build
npx --yes kronforge validate .
```

---

## 2. Gates Progresivos por Ciclo (Objetivo Release Readiness)

| Gate | Ciclo de Activación | Comando / Control | Umbral de Aceptación |
|---|---|---|---|
| **Seguridad Dependencias** | Ciclo 1 | `npm --prefix frontend/kronlearn-app audit --audit-level=high` | `0` critical, `0` high |
| **Lint & Template A11y** | Ciclo 1 | `npm --prefix frontend/kronlearn-app run lint` | `0` errores ESLint / `angular-eslint` |
| **TypeScript Estricto** | Ciclo 1 | `npx tsc -p tsconfig.app.json --noEmit` | `0` errores, `0` nuevos `any` |
| **Unit & Contract Tests** | Ciclo 1 | `npm --prefix frontend/kronlearn-app run test` (Vitest) | 100% pass en `core/`, `design-system/` y flujos críticos |
| **Design System Hygiene** | Ciclo 2–3 | Script de auditoría CSS/SVG | `0` hex hardcodeados en vistas migradas; `0` SVG inseguros |
| **Bundle & Style Budgets** | Ciclo 4–8 | `ng build --configuration production` | Initial ≤ 300 kB raw; `anyComponentStyle` ≤ 12 kB |
| **E2E + WCAG 2.2 AA** | Ciclo 8 | `npx playwright test` + `axe-core` | 100% flujos verdes; `0` violaciones `critical`/`serious` |
| **Lighthouse CI** | Ciclo 8–9 | `lhci autorun` | Perf ≥ 90, A11y = 100, BP = 100, SEO = 100 (públicas) |
