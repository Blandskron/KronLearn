from sqlalchemy import (
    create_engine, MetaData, Column,
    Integer, String, DateTime, UniqueConstraint, func
)
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import get_settings
from sqlalchemy import inspect

settings = get_settings()
engine = create_engine(settings.DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()
metadata_obj = MetaData()


class UserPoints(Base):
    __tablename__ = "user_points"

    user_ref = Column(String(50), primary_key=True, index=True, nullable=False)
    total_points = Column(Integer, nullable=False, default=0)
    last_updated = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("user_ref", name="uq_user_points_user_ref"),
    )


def init_db():
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    if "user_points" not in existing_tables:
        Base.metadata.create_all(bind=engine)
