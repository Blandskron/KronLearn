# app/models/challenge.py
from sqlalchemy import Column, String, Integer, ForeignKey, JSON, DateTime, UUID
from sqlalchemy.orm import relationship
from app.models.base import Base


class Challenge(Base):
    __tablename__ = "challenges"

    id = Column(UUID(as_uuid=True), primary_key=True)
    from_user_ref = Column(String, nullable=False)
    to_user_ref = Column(String, nullable=False)
    module_id = Column(UUID(as_uuid=True), ForeignKey("modules.id"), nullable=True)
    payload = Column(JSON)
    status = Column(String(20), default="sent")
    from_animal_id = Column(Integer, ForeignKey("animal_archetypes.id"))
    created_at = Column(DateTime)
    accepted_at = Column(DateTime)
    completed_at = Column(DateTime)

    module = relationship("Module", backref="challenges")
    animal = relationship("AnimalArchetype")
