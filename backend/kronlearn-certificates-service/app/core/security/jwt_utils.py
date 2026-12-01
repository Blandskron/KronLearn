from typing import Any
import jwt  # PyJWT
from fastapi import HTTPException, status
from app.core.config import get_settings
from app.core.security.key_loader import get_jwt_public_key

settings = get_settings()


def verify_jwt_and_get_payload(token: str) -> dict[str, Any]:
    """Verifica que el token esté firmado con la clave pública."""
    try:
        payload = jwt.decode(
            token,
            get_jwt_public_key(),
            algorithms=[settings.JWT_ALG],
            options={"verify_aud": False},
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expirado"
        )
    except jwt.InvalidSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Firma inválida"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido"
        )
