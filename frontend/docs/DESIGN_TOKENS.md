# DESIGN_TOKENS — Arquitectura de Tokens de 3 Niveles (DTCG-Aligned)

> **Estado actual:** `src/app/design-system/tokens.css` (81 líneas) mezcla primitivos y semánticos en un solo archivo y solo es consumido por ~50% de las hojas CSS (23 CSS tienen 0 `var(--*)`).  
> **Objetivo (Ciclo 2):** Separar en 3 capas (`primitives`, `semantic`, `component`) con formato interoperable compatible con **Design Tokens Community Group (DTCG)**.

---

## 1. Arquitectura de 3 Niveles

```text
src/styles/tokens/
├── tokens.dtcg.json      # Fuente canónica interoperable (DTCG)
├── primitives.css        # Nivel 1: valores crudos (escala cromática, tipografía, espaciado, radios, z-index)
├── semantic.css          # Nivel 2: intención visual por tema ([data-theme="light" | "dark"])
└── component.css         # Nivel 3: tokens específicos de componentes (--kl-btn-*, --kl-card-*, --kl-input-*)
```

### Nivel 1 — Primitive Tokens (`primitives.css`)
- **Colores base:** `--kl-blue-50..900` (`600: #2563EB`), `--kl-green-50..900` (`500: #22C55E`, `700: #15803D`), `--kl-violet-50..900` (`500: #8B5CF6`, `600: #7C3AED`), `--kl-amber-50..900` (`500: #F59E0B`, `700: #B45309`), `--kl-coral-50..900` (`500: #F97316`, `700: #C2410C`), `--kl-red-50..900` (`600: #DC2626`), `--kl-slate-50..950` (`50: #F8FAFC`, `900: #0F172A`).
- **Escala tipográfica (modular `1.2`):** `--kl-text-xs` (`0.75rem`), `--kl-text-sm` (`0.875rem`), `--kl-text-base` (`1rem`), `--kl-text-lg` (`1.125rem`), `--kl-text-xl` (`1.25rem`), `--kl-text-2xl` (`1.5rem`), `--kl-text-3xl` (`1.875rem`), `--kl-text-4xl` (`2.25rem`).
- **Espaciado (base 4px):** `--kl-space-1` (`4px`) a `--kl-space-16` (`64px`).
- **Radios:** `--kl-radius-sm` (`6px`), `--kl-radius-md` (`12px`), `--kl-radius-lg` (`16px`), `--kl-radius-xl` (`24px`), `--kl-radius-full` (`9999px`).
- **Z-Index:** `--kl-z-base: 0`, `--kl-z-sticky: 20`, `--kl-z-topbar: 50`, `--kl-z-dropdown: 100`, `--kl-z-modal: 200`, `--kl-z-toast: 300`.
- **Breakpoints documentados:** `sm: 640px`, `md: 768px`, `lg: 1024px`, `xl: 1280px`, `2xl: 1536px`.
- **Motion:** `--kl-ease-standard: cubic-bezier(0.2, 0.8, 0.2, 1)`, `--kl-duration-fast: 150ms`, `--kl-duration-normal: 220ms`, `--kl-duration-slow: 320ms`.

### Nivel 2 — Semantic Tokens (`semantic.css`)
| Token Semántico | Modo Light (`[data-theme="light"]`) | Modo Dark (`[data-theme="dark"]`) |
|---|---|---|
| `--bg-canvas` | `#F8FAFC` (`--kl-slate-50`) | `#0F172A` (`--kl-slate-900`) |
| `--bg-surface` | `#FFFFFF` | `#162036` |
| `--bg-surface-elevated` | `#F1F5F9` (`--kl-slate-100`) | `#1E293B` (`--kl-slate-800`) |
| `--bg-glass` | `rgba(255, 255, 255, 0.82)` | `rgba(22, 32, 54, 0.78)` |
| `--text-primary` | `#0F172A` | `#F8FAFC` |
| `--text-secondary` | `#334155` | `#CBD5E1` |
| `--text-muted` | `#475569` | `#94A3B8` |
| `--border-subtle` | `rgba(15, 23, 42, 0.12)` | `rgba(248, 250, 252, 0.12)` |
| `--border-strong` | `rgba(37, 99, 235, 0.45)` | `rgba(96, 165, 250, 0.45)` |
| `--accent-primary` | `#2563EB` | `#60A5FA` |
| `--accent-ai` | `#7C3AED` | `#A78BFA` |
| `--status-success-text` | `#15803D` | `#4ADE80` |
| `--status-warning-text` | `#B45309` | `#FBBF24` |
| `--status-danger-text` | `#DC2626` | `#F87171` |
| `--focus-ring` | `0 0 0 3px rgba(37, 99, 235, 0.35)` | `0 0 0 3px rgba(96, 165, 250, 0.45)` |

### Nivel 3 — Component Tokens (`component.css`)
- Botones (`--kl-btn-radius`, `--kl-btn-py`, `--kl-btn-px`, `--kl-btn-primary-bg`, `--kl-btn-primary-fg`).
- Inputs (`--kl-input-bg`, `--kl-input-border`, `--kl-input-focus-border`, `--kl-input-height`).
- Tarjetas Bento (`--kl-card-bg`, `--kl-card-border`, `--kl-card-radius`, `--kl-card-shadow`).
- Navegación (`--kl-topbar-height: 64px`, `--kl-sidebar-width: 248px`).

---

## 2. Regla de Migración sin Rupturas
Durante Ciclo 2, los alias heredados (`--kron-indigo`, `--learning-violet`, `--knowledge-cyan`, `--mastery-emerald`, `--achievement-gold`, `--danger-rose`) se mantendrán mapeados a los nuevos tokens semánticos hasta completar la migración de las 40 hojas CSS heredadas.
