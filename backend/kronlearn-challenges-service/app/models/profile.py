# app/models/profile.py
# © 2025 Blandskron SpA — Developed by Bastián Landskron & Matías Cataldo

from sqlalchemy import Column, Integer, String, Date, JSON, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_ref = Column(String, unique=True, nullable=False)
    nationality = Column(String(100))
    birth_date = Column(Date)
    epistemic_level = Column(String(50))
    last_animal_id = Column(Integer, ForeignKey("animal_archetypes.id"))
    personality_traits = Column(JSON)
    leadership_style = Column(String(100))
    stress_tolerance = Column(Integer)
    motivation_level = Column(Integer)
    cognitive_score = Column(JSON)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

    # La relación se inicializa luego (para evitar problemas de carga circular)
    animal = None


# 🔁 Import diferido para evitar circular dependency
from app.models.animal_archetype import AnimalArchetype
Profile.animal = relationship(AnimalArchetype, backref="profiles")
