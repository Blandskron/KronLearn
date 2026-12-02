# DESIGN_SYSTEM — KronLearn Adaptive Design System

> **Identidad visual original** que sintetiza claridad estructural educativa (inspiración conceptual Busuu), gamificación amigable y expresiva (inspiración Duolingo) y aprendizaje visual interactivo (inspiración Brilliant), sin imitar ninguna plataforma existente.

---

## 1. Pilares Visuales y de Experiencia

1. **Learning Experience First:** Máxima legibilidad, jerarquía tipográfica clara y progresive disclosure para reducir carga cognitiva.
2. **Soft UI & Bento Grid:** Superficies suaves con bordes sutiles, elevaciones controladas y retículas modulares adaptables a desktop, tablet y mobile.
3. **Friendly Gamification:** Recompensas visuales (rachas, hitos, medallas) subordinadas al dominio académico real, sin patrones manipulativos.
4. **Universalidad Temática:** Neutro y versátil para servir por igual a programación, física, finanzas, historia, idiomas, arte o liderazgo.
5. **Temas Duales + Automático:** Soporte nativo de primer nivel para `light`, `dark` y `system` (sincronizado con `prefers-color-scheme`) más preparación para `forced-colors` / alto contraste.

---

## 2. Paleta Cromática Oficial y Validación de Contraste (WCAG 2.2 AA)

| Rol | Token Primitivo | Hex | Contraste sobre `#F8FAFC` (Light) | Contraste sobre `#0F172A` (Dark) | Uso Recomendado |
|---|---|---|---|---|---|
| **Primary Blue** | `--kl-blue-600` | `#2563EB` | **5.0:1** (AA texto normal) | Usar `--kl-blue-400` (`#60A5FA`, **7.5:1**) | CTA primario, foco, enlaces activos |
| **Learning Green** | `--kl-green-600` / `500` | `#16A34A` / `#22C55E` | `#16A34A` (**3.3:1** UI / texto grande; usar `#15803D` **4.9:1** en texto normal) | `#22C55E` (**8.4:1**) | Progreso completado, acierto formativo |
| **AI Violet** | `--kl-violet-600` / `500` | `#7C3AED` / `#8B5CF6` | `#7C3AED` (**5.7:1**) | `#A78BFA` (**7.2:1**) | Generación adaptativa, badges IA |
| **Achievement Gold** | `--kl-amber-600` / `500` | `#D97706` / `#F59E0B` | `#B45309` (**4.9:1** en texto) | `#F59E0B` (**8.9:1**) | Logros, medallas, hitos |
| **Energy Coral** | `--kl-coral-600` / `500` | `#EA580C` / `#F97316` | `#C2410C` (**5.1:1** en texto) | `#FB923C` (**8.2:1**) | Rachas diarias, alertas cálidas |
| **Error Red** | `--kl-red-600` | `#DC2626` | **4.6:1** (AA texto normal) | `#F87171` (**6.8:1**) | Errores, validación, estados críticos |
| **Cloud White** | `--kl-slate-50` | `#F8FAFC` | Fondo canvas Light | Texto primario Dark (**16.9:1**) | Superficie base Light / texto Dark |
| **Midnight Navy** | `--kl-slate-900` | `#0F172A` | Texto primario Light (**16.9:1**) | Fondo canvas Dark | Superficie base Dark / texto Light |

> **Regla de accesibilidad:** Nunca usar `#22C55E`, `#F59E0B` o `#F97316` como color de texto pequeño sobre `#F8FAFC`; usar sus variantes semánticas `-text` (`#15803D`, `#B45309`, `#C2410C`) para asegurar ratio ≥ 4.5:1.

---

## 3. Tipografía

- **Display / Títulos:** `'Nunito Sans', system-ui, sans-serif` (cálida, geométrica, amigable y profesional).
- **Cuerpo / UI:** `'Inter', system-ui, -apple-system, sans-serif` (legibilidad óptima en pantallas de estudio).
- **Código / Datos Técnicos:** `'JetBrains Mono', ui-monospace, monospace`.
- **Carga óptima:** Fuentes self-hosted en `public/assets/fonts/` (`woff2`, `font-display: swap`) para eliminar bloqueo de LCP y dependencias externas en CSP.

---

## 4. Estrategia de Temas (`ThemeService`)

- Atributo `data-theme="dark" | "light"` en `<html>` gestionado por `ThemeService` (inicializado en `provideAppInitializer`).
- Preferencia persistida en `SafeStorageService` (`kronlearn.theme`), preservada al cerrar sesión o entrar a `/login`.
- Tres modos soportados: `light`, `dark`, `system` (listener reactivo de `window.matchMedia('(prefers-color-scheme: dark)')`), con alternancia rápida clara en el header de todas las rutas (públicas, auth, onboarding y app).
- **Regla cero colores hardcodeados:** Toda hoja CSS de feature consume exclusivamente **Semantic Tokens** (`--bg-*`, `--text-*`, `--border-*`, `--accent-*`).
