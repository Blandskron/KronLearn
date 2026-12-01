# app/models/user_points.py
from sqlalchemy import Column, String, Integer, DateTime
from app.models.base import Base


class UserPoints(Base):
    __tablename__ = "user_points"

    user_ref = Column(String, primary_key=True)
    total_points = Column(Integer, nullable=False, default=0)
    last_updated = Column(DateTime)
