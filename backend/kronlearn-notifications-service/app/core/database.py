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
    """No-op: la creación de tablas está centralizada en db/."""
    return None
