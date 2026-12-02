# ILLUSTRATION_SYSTEM — KronLearn Illustration System & Mascota Original

> Identidad vectorial original de KronLearn: cálida, tecnológica, educativa, universal para cualquier edad y disciplina, y 100% libre de referencias o copias de otras plataformas.

---

## 1. Lenguaje Gráfico

- **Geometría:** Formas modulares redondeadas (radios suaves, cápsulas, nodos conectados y planos limpios) que evocan conocimiento estructurado y adaptabilidad.
- **Paleta:** Construida exclusivamente sobre los tokens de `DESIGN_TOKENS.md` (Primary Blue `#2563EB`, Learning Green `#22C55E`, AI Violet `#8B5CF6`, Achievement Gold `#F59E0B`, Energy Coral `#F97316`) con superficies adaptables a `light` y `dark`.
- **Profundidad:** Flat Vector Illustration con capas sutiles de opacidad (sin fotorrealismo pesado ni gradientes estridentes), manteniendo peso objetivo **< 15 KB** por ilustración optimizada con SVGO.

---

## 2. Escenas Vectoriales Requeridas (`public/assets/illustrations/`)

| Escena | `viewBox` Estándar | Uso en el Producto |
|---|---|---|
| `hero-adaptive-learning.svg` | `0 0 640 480` | Hero de Landing Page: mapa adaptativo conectando múltiples disciplinas |
| `course-generation.svg` | `0 0 480 320` | Sección de generación de cursos y estado `ai-generating` |
| `onboarding-welcome.svg` | `0 0 400 300` | Flujo `/profile/init` y bienvenida |
| `empty-courses.svg` | `0 0 320 240` | Estado vacío cuando el estudiante aún no genera su primer curso |
| `empty-notifications.svg` | `0 0 320 240` | Bandeja de notificaciones sin pendientes |
| `empty-certificates.svg` | `0 0 320 240` | Wallet de certificados antes del primer logro |
| `celebration-milestone.svg` | `0 0 400 300` | Nivel superado / curso completado / certificado emitido |
| `error-network.svg` | `0 0 320 240` | Estado de error recuperable / offline |
| `error-not-found.svg` | `0 0 400 300` | Página 404 y 403 |

---

## 3. Mascota Tecnológica Original: **Kroni** (Compañero de Aprendizaje)

- **Concepto:** Un núcleo geométrico modular amigable (forma de prisma/esfera cristalina con visor expresivo minimalista y anillo orbital sutil), representando aprendizaje adaptativo sin parecer un animal ni copiar mascotas existentes.
- **Ubicación:** `public/assets/mascot/` (`viewBox="0 0 240 240"`).
- **Estados Expresivos (6 variantes SVG):**
  1. `kroni-welcome.svg`: Saludo en onboarding y landing.
  2. `kroni-thinking.svg`: Estado real `ai-generating` (procesando contenido/evaluación).
  3. `kroni-encouraging.svg`: Retroalimentación formativa cuando el estudiante necesita reintentar.
  4. `kroni-celebrating.svg`: Logro desbloqueado o certificado emitido.
  5. `kroni-focus.svg`: Modo estudio / descanso cognitivo (modal de fatiga).
  6. `kroni-offline.svg`: Estado sin conexión o error de servicio.

---

## 4. Extensibilidad Multidisciplinaria y Seguridad

- Ninguna disciplina nueva requiere crear ilustraciones obligatorias: el sistema combina la paleta semántica + `universal-topic.svg` como fallback automático.
- Todas las ilustraciones pasan por SVGO y verificación automática en CI (cero `<script>`, cero `on*`, cero enlaces externos).
- Microinteracciones CSS (flotación suave, pulso) deshabilitadas automáticamente bajo `@media (prefers-reduced-motion: reduce)`.
