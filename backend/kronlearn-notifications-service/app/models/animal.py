from sqlalchemy import Column, Integer, String, Text, JSON, ForeignKey, TIMESTAMP, func
from app.core.database import Base

class AnimalArchetype(Base):
    __tablename__ = "animal_archetypes"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    strengths = Column(JSON)
    weaknesses = Column(JSON)

class UserAnimalHistory(Base):
    __tablename__ = "user_animal_history"
    id = Column(Integer, primary_key=True)
    user_ref = Column(String, nullable=False)
    animal_id = Column(Integer, ForeignKey("animal_archetypes.id"))
    reason = Column(Text)
    assigned_at = Column(TIMESTAMP, server_default=func.now())
