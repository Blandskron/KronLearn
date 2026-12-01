from typing import Generator
from fastapi import Header, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.security.jwt_utils import verify_jwt_and_get_payload


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, object]:
    """
    Espera header: Authorization: Bearer <token>
    Devuelve el payload del JWT si es válido.
    """
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Falta token Bearer",
        )
    token = authorization.split(" ", 1)[1].strip()
    payload = verify_jwt_and_get_payload(token)
    return payload
