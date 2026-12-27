"""Catálogo de rangos e insignias de rango. Gamificación es su única fuente en el ecosistema."""

from dataclasses import dataclass

from kronlearn_shared.contracts import TierContract

from app.core.config import get_settings

# (código estable, nombre visible). El orden define el nivel (1..N).
_TIERS: tuple[tuple[str, str], ...] = (
    ("explorador", "Explorador"),
    ("practicante", "Practicante"),
    ("especialista", "Especialista"),
    ("estratega", "Estratega"),
    ("maestro", "Maestro"),
)


@dataclass(frozen=True)
class Tier:
    level: int
    code: str
    name: str
    min_points: int

    @property
    def badge_code(self) -> str:
        """Código de la insignia que se obtiene al alcanzar este rango (formato heredado de activities)."""
        return f"BADGE-TIER-{self.level}-{self.name.upper()}"

    def to_contract(self) -> TierContract:
        return TierContract(level=self.level, code=self.code, name=self.name, min_points=self.min_points)


def catalog() -> list[Tier]:
    step = get_settings().POINTS_PER_TIER
    return [Tier(level=i, code=code, name=name, min_points=(i - 1) * step) for i, (code, name) in enumerate(_TIERS, 1)]


def tier_for(points: int) -> Tier:
    reached = [t for t in catalog() if points >= t.min_points]
    return reached[-1]


def next_tier(tier: Tier) -> Tier | None:
    tiers = catalog()
    return tiers[tier.level] if tier.level < len(tiers) else None


def badge_tiers_up_to(points: int) -> list[Tier]:
    """Rangos con insignia alcanzados con ``points``. El rango inicial no tiene insignia: se tiene al empezar."""
    return [t for t in catalog() if t.level >= 2 and points >= t.min_points]
