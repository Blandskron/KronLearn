from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Integer, JSON, String, Text, TIMESTAMP, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AnimalArchetype(Base):
    __tablename__ = "animal_archetypes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    strengths: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    weaknesses: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)


class UserAnimalHistory(Base):
    __tablename__ = "user_animal_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    animal_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("animal_archetypes.id"), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
