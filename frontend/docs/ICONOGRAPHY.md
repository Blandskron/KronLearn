# ICONOGRAPHY — Sistema de Iconografía Vectorial SVG de KronLearn

> **Hallazgo base:** 63 archivos del frontend dependen de emojis Unicode (`🧠`, `🎯`, `📊`, `🔥`, `🏆`, `🔒`) para comunicar acciones, estados y disciplinas. Los emojis varían según SO, fallan en contraste y restan identidad profesional.

---

## 1. Estándares Vectoriales

| Categoría | Ubicación | `viewBox` | Trazo / Estilo | Color |
|---|---|---|---|---|
| **UI & Navegación** | `public/assets/icons/ui/` | `0 0 24 24` | `stroke-width="1.75"`, `linecap="round"`, `linejoin="round"` | `currentColor` |
| **Disciplinas (Subjects)** | `public/assets/icons/subjects/` | `0 0 64 64` | Flat vector geométrico redondeado, 2 tonos + acento | Variables CSS (`--kl-icon-primary`, `--kl-icon-accent`) |
| **Aprendizaje (Learning)** | `public/assets/icons/learning/` | `0 0 64 64` | Lecciones, módulos, evaluaciones, proyectos, rúbricas, flashcards | Variables CSS por tema |
| **Recompensas (Achievements)** | `public/assets/icons/achievements/` | `0 0 128 128` | Medallas, trofeos, rachas, niveles, certificados | Paleta Achievement Gold / Energy Coral / AI Violet |

---

## 2. Cobertura Inicial Requerida (Ciclo 3)

- **UI (`24x24`):** `home`, `book`, `brain`, `chat`, `trophy`, `flame`, `bell`, `shield`, `settings`, `sun`, `moon`, `logout`, `arrow-left`, `check`, `x`, `lock`, `unlock`, `eye`, `eye-off`, `search`, `download`, `share`, `sparkles`, `refresh`, `alert`.
- **Disciplinas (`64x64`):** `programming`, `mathematics`, `physics`, `chemistry`, `biology`, `cybersecurity`, `leadership`, `business`, `languages`, `history`, `art`, `design`, `engineering`, `social-sciences`, más un icono genérico `universal-topic` para cualquier disciplina nueva sin modificar el frontend.
- **Aprendizaje (`64x64`):** `lesson`, `module`, `assessment`, `project`, `certificate`, `flashcard`, `sandbox`.
- **Logros (`128x128`):** `medal-bronze`, `medal-silver`, `medal-gold`, `trophy`, `xp-crystal`, `streak-flame`, `level-up`.

---

## 3. Implementación Segura en Angular (`KlIconComponent` + `IconRegistryService`)

1. **Optimización obligatoria con SVGO** en CI/build (removiendo metadatos, IDs colisionantes y atributos innecesarios).
2. **Política de seguridad SVG (Cero XSS):**
   - Prohibidos `<script>`, `<foreignObject>`, atributos `on*` (`onload`, `onclick`), `javascript:` y referencias externas (`href="http..."`).
   - **Prohibido usar `bypassSecurityTrustHtml`** para renderizar SVG dinámicos. Los iconos se cargan como `<img src="/assets/icons/..." />` (con `CSS mask-image` para `currentColor` en iconos `24x24`) o como templates SVG estáticos declarados en Angular (compilados y sanitizados por el compilador de Angular).
3. **Accesibilidad:**
   - Icono decorativo (junto a texto): `aria-hidden="true"`, `alt=""`.
   - Icono informativo (botón solo-icono): `aria-label` obligatorio en el botón padre o `role="img"` + `aria-label` en el icono.
4. **Coexistencia controlada con `lucide-angular`:** Mantener `lucide-angular` solo como respaldo temporal durante Ciclos 2–3 y reemplazarlo progresivamente en vistas críticas por la biblioteca propia de KronLearn.
