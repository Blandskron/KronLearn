# KronLearn Adaptive Design System

Sistema visual unificado del frontend de KronLearn, basado en tokens CSS de 3 niveles, soporte nativo de temas (`dark`, `light`, `system`) y recursos vectoriales SVG propios.

## 1. Tokens de 3 Niveles (`kronlearn-app/src/styles/tokens/`)
- **`tokens.dtcg.json`**: Fuente canónica en formato DTCG.
- **`primitives.css`**: Escalas cromáticas (`#2563EB`, `#22C55E`/`#15803D`, `#8B5CF6`/`#7C3AED`, `#F59E0B`/`#B45309`, `#F97316`/`#C2410C`, `#DC2626`, `#F8FAFC`, `#0F172A`), tipografía (`Nunito Sans`, `Inter`, `JetBrains Mono`), espaciados (`4px`–`64px`), radios, `z-index` y curvas de movimiento.
- **`semantic.css`**: Superficies, textos, bordes y estados por tema (`[data-theme="dark"]` y `[data-theme="light"]`) con contraste WCAG 2.2 AA (≥ 4.5:1).
- **`component.css`**: Tokens de botones, inputs, tarjetas Bento y barra de navegación.

## 2. Temas (`ThemeService`)
Inicializado al arranque en `app.config.ts` mediante `provideAppInitializer`, persistido en `SafeStorageService` (`kronlearn.theme`) y sincronizado con `prefers-color-scheme`.

## 3. Componentes Atomic Design (`src/app/design-system/`)
- **Atoms:** `KlButtonComponent`, `KlIconComponent` (SVG seguro sin `bypassSecurityTrustHtml`), `KlSkeletonComponent`, `BadgeComponent`, `AiDisclosureBadgeComponent`, `ProgressTrackerComponent`.
- **Molecules:** `KlFormFieldComponent`, `StateViewComponent`.
- **Organisms:** `BentoCardComponent`, `KlLearningPathComponent` (nodos + lista accesible `<ol>`).
- **Templates:** `KlAuthLayoutComponent`.

## 4. Identidad SVG y Mascota Kroni (`public/assets/`)
- **Mascota (`mascot/`):** `kroni-welcome.svg`, `kroni-thinking.svg`, `kroni-celebrating.svg` (`viewBox="0 0 240 240"`).
- **Ilustraciones e Iconos:** `illustrations/hero-adaptive-learning.svg`, `icons/subjects/{programming,universal-topic}.svg`, `icons/achievements/medal-gold.svg`.
- Todos los SVG están libres de `<script>`, `<foreignObject>`, handlers `on*` y enlaces externos.
