# ANGULAR_ENGINEERING_STANDARDS — Estándares de Ingeniería Angular y TypeScript

> **Fuentes oficiales:** `angular.dev/style-guide`, `angular.dev/best-practices/*`, `typescriptlang.org/docs`, `rxjs.dev`.

---

## 1. Estándares Obligatorios de Angular (v20.3+ → v21/22)

| Práctica | Estándar Obligatorio en KronLearn | Prohibido |
|---|---|---|
| **Componentes** | `standalone: true` (o implícito en Angular 19+), `ChangeDetectionStrategy.OnPush` obligatorio en el 100% de componentes. | `NgModule`, `ChangeDetectionStrategy.Default`. |
| **Inyección** | `inject()` exclusivamente. | Inyección por constructor (`constructor(private svc: ...)`). |
| **Reactividad** | `signal()`, `computed()`, `input()`, `input.required()`, `output()`, `model()`, `viewChild()`. | `@Input()`, `@Output()`, cálculos pesados en templates, `effect()` para sincronizar estado derivable. |
| **Control Flow** | `@if`, `@for (item of items(); track item.id)`, `@switch`, `@defer`. | `*ngIf`, `*ngFor`, `*ngSwitch`, `track $index` en listas mutables. |
| **Suscripciones** | `toSignal()` o `.pipe(takeUntilDestroyed(this.destroyRef))`. | `.subscribe()` sin limpieza; suscripciones anidadas. |
| **Rutas y Guards** | `loadComponent` / `loadChildren` en todas las features; guards e interceptors funcionales (`CanActivateFn`, `HttpInterceptorFn`). | Imports eager de páginas en `app.routes.ts`; guards de clase. |
| **Zoneless** | Preparar el 100% de componentes con `OnPush` + Signals para habilitar `provideZonelessChangeDetection()` y eliminar `zone.js`. | Mutaciones implícitas fuera de Signals que dependan de `zone.js`. |
| **SSR Safety** | Todo acceso a `localStorage`, `window`, `document` encapsulado en `SafeStorageService` / `isPlatformBrowser(inject(PLATFORM_ID))`. | Acceso directo a globales del navegador en servicios o `ngOnInit`. |
| **Imágenes y SVG** | `NgOptimizedImage` para imágenes raster; `KlIconComponent` + `IconRegistryService` para SVG optimizados. | Emojis como iconografía principal; `bypassSecurityTrustHtml`. |

---

## 2. Estándares Estrictos de TypeScript (`tsconfig.json`)

### Flags actuales vs. objetivo (Ciclo 1)
Actualmente activos: `strict`, `noImplicitOverride`, `noPropertyAccessFromIndexSignature`, `noImplicitReturns`, `noFallthroughCasesInSwitch`, `strictTemplates`, `strictInjectionParameters`, `strictInputAccessModifiers`, `typeCheckHostBindings`.

Flags a activar progresivamente en **Ciclo 1**:
- `noUncheckedIndexedAccess: true`
- `exactOptionalPropertyTypes: true`
- `useUnknownInCatchVariables: true`
- `noUnusedLocals: true` y `noUnusedParameters: true`

### Reglas de Tipado y Validación Runtime
- **Cero `any` nuevos** (eliminar las 44 ocurrencias actuales en 23 archivos).
- **Cero `@ts-ignore` / `@ts-expect-error`** sin issue y fecha de retiro.
- **Validación en frontera de API e IA:** Todo payload recibido desde microservicios o modelos de IA pasa por validadores/type guards explícitos (o esquemas ligeros) antes de entrar a los Signals de UI.
- **Errores tipados:** Usar Discriminated Unions (`type AsyncState<T> = { status: 'idle' } | { status: 'loading' } | { status: 'error'; message: string; retryable: boolean } | { status: 'ready'; data: T }`).

---

## 3. Límites de Complejidad y Convenciones de Código

- **Tamaño máximo de archivo:** Componente TS ≤ 200 líneas; Template HTML ≤ 180 líneas; Hoja CSS ≤ 200 líneas (sin excepción para `dashboard.page.*`, que debe descomponerse).
- **Logging:** Prohibido `console.log`/`warn`/`error` directo en producción; usar `LoggerService` centralizado.
- **Linter (Ciclo 1):** ESLint 9 flat config con `angular-eslint` (`@angular-eslint/template/accessibility-*`, `@angular-eslint/prefer-on-push-component-change-detection`, `@angular-eslint/prefer-standalone`, `@typescript-eslint/no-explicit-any`).
- **Formato:** Prettier (`printWidth: 100`, `singleQuote: true`, parser `angular` para HTML) ya configurado en `package.json:18-29`.
