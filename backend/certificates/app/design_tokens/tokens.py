"""KronLearn Certificate Design System — Design Tokens.

Jerarquía: BLANDSKRON -> Kron Core -> KronLearn Verifiable Academic Credentials.
Formato principal: Light Academic (impresión y web).
Variante opcional: Dark Premium (solo distribución digital).
"""

COLORS = {
    "kron_midnight": "#090E1A",
    "kron_indigo": "#6366F1",
    "deep_slate": "#151D30",
    "learning_white": "#F5F7FC",
    "achievement_gold": "#F59E0B",
    "institutional_gold": "#B39453",
    "mastery_emerald": "#10B981",
    "slate_muted": "#475569",
    "border_light": "#CBD5E1",
}

THEMES = {
    "light": {
        "name": "light",
        "bg": "#FFFFFF",
        "surface": "#F5F7FC",
        "text_primary": "#090E1A",
        "text_secondary": "#151D30",
        "text_muted": "#475569",
        "accent": "#6366F1",
        "gold": "#B39453",
        "border": "#CBD5E1",
    },
    "dark": {
        "name": "dark",
        "bg": "#090E1A",
        "surface": "#151D30",
        "text_primary": "#F5F7FC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "accent": "#6366F1",
        "gold": "#B39453",
        "border": "rgba(179, 148, 83, 0.35)",
    },
}

TYPOGRAPHY = {
    "display": "'Plus Jakarta Sans', 'Inter', 'DejaVu Sans', sans-serif",
    "academic": "'Source Serif 4', 'Georgia', 'DejaVu Serif', serif",
    "sans": "'Inter', 'DejaVu Sans', sans-serif",
    "mono": "'JetBrains Mono', 'DejaVu Sans Mono', monospace",
}

PAGE_FORMAT = {
    "size": "A4 landscape",
    "width_mm": 297,
    "height_mm": 210,
    "safe_margin_mm": 12,
}
