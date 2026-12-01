# app/models/animal_archetype.py
from sqlalchemy import Column, Integer, String, JSON
from app.models.base import Base


class AnimalArchetype(Base):
    __tablename__ = "animal_archetypes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(String)
    strengths = Column(JSON)
    weaknesses = Column(JSON)
