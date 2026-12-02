# Design Tokens (`DESIGN_TOKENS.md`)

Fuente única en código: [tokens.css](../kronlearn-app/src/app/design-system/tokens.css).

## Paleta Principal
| Token | Valor | Uso Semántico |
| --- | --- | --- |
| `--kron-indigo` | `#6366F1` | Acción primaria, foco, identidad Kron |
| `--learning-violet` | `#8B5CF6` | Capacidades IA, generación curricular |
| `--knowledge-cyan` | `#22D3EE` | Progreso activo, rutas y enlaces informativos |
| `--mastery-emerald` | `#10B981` | Dominio, aprobación, certificados válidos |
| `--achievement-gold` | `#F59E0B` | Logros, rachas, advertencias |
| `--kron-midnight` | `#090E1A` | Fondo principal en Dark Mode (por defecto) |
| `--deep-slate` | `#151D30` | Superficies/tarjetas en Dark Mode |
| `--learning-white` | `#F5F7FC` | Fondo principal en Light Mode y texto principal en Dark |

## Tipografía, Espaciado y Geometría
- **Títulos**: `Plus Jakarta Sans` | **Interfaz**: `Inter` | **Contenido académico**: `Inter` / `Source Serif 4` | **Código**: `JetBrains Mono`.
- **Espaciado**: Múltiplos de `4px` y `8px` (`--space-1` a `--space-16`).
- **Radios**: `12px` (`--radius-md`), `16px` (`--radius-lg`), `24px` (`--radius-xl`).
- **Microinteracciones**: `150ms`–`250ms` (`cubic-bezier(0.2, 0.8, 0.2, 1)`), respetando `prefers-reduced-motion`.
