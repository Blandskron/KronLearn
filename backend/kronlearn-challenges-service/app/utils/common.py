# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Utilidades comunes del microservicio Challenges.

Incluye funciones auxiliares para comunicación HTTP entre microservicios
y manejo de sesiones de base de datos.
"""

import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import get_settings

settings = get_settings()

# =============================================================
# Conexión a la base de datos (sin cambios en estructura)
# =============================================================

# ⚠️ DATABASE_URL debe venir en formato `postgresql+psycopg://`
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Initialize database tables"""
    # Import all models so they are registered with Base.metadata
    from app.models.base import Base
    from app.models import (
        challenge,
        profile,
        certificate,
        user_module_progress,
        animal_archetype,
        module,
        user_points,
    )
    Base.metadata.create_all(bind=engine)


# =============================================================
# Funciones auxiliares para comunicación entre microservicios
# =============================================================

DEFAULT_TIMEOUT = 6  # segundos

def get_external_json(url: str) -> dict:
    """Realiza una solicitud GET y devuelve el JSON."""
    response = requests.get(url, timeout=DEFAULT_TIMEOUT)
    response.raise_for_status()
    return response.json()

def post_external_json(url: str, payload: dict) -> dict:
    """Realiza una solicitud POST con JSON y devuelve la respuesta."""
    response = requests.post(url, json=payload, timeout=DEFAULT_TIMEOUT)
    # No todos los endpoints devuelven JSON, manejamos ambos casos
    try:
        response.raise_for_status()
        return response.json() if response.content else {}
    except requests.RequestException as e:
        raise RuntimeError(f"Error al llamar a {url}: {str(e)}") from e
