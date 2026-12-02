from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, MetaData, String, UniqueConstraint, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.core.config import get_settings

settings = get_settings()
engine = create_engine(settings.DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Base declarativa SQLAlchemy 2.0 para Gamification."""


metadata_obj = MetaData()


class UserPoints(Base):
    __tablename__ = "user_points"

    user_ref: Mapped[str] = mapped_column(String(128), primary_key=True, index=True, nullable=False)
    total_points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    __table_args__ = (UniqueConstraint("user_ref", name="uq_user_points_user_ref"),)
