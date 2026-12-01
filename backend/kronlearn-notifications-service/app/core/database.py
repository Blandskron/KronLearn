# app/core/database.py
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import create_engine
from app.core.config import settings  # si ya tienes settings con la URL

# Base declarative para todos los modelos
Base = declarative_base()

# Configurar motor y sesión
engine = create_engine(settings.DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

def init_db():
    """Initialize database tables"""
    # Import models here so they are registered with Base.metadata
    from app.models import notification
    Base.metadata.create_all(bind=engine)
