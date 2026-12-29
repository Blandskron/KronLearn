import hmac
from typing import Generator
from fastapi import Depends, Header, HTTPException, status
from kronlearn_shared.security import AuthUser, SERVICE_SUBJECT_TYPES, extract_service_identity
from sqlalchemy.orm import Session
from app.core.config import get_settings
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


def _has_privilege(payload: dict[str, object], allowed: set[str]) -> bool:
    for claim in ("groups", "roles", "scopes"):
        val = payload.get(claim)
        if isinstance(val, str):
            items = {s.strip().lower() for s in val.split() if s.strip()}
        elif isinstance(val, (list, tuple, set)):
            items = {str(s).strip().lower() for s in val}
        else:
            items = set()
        if items & allowed:
            return True
    return False


def require_admin_user(user: dict[str, object] = Depends(get_current_user)) -> dict[str, object]:
    """Exige rol admin/issuer para operaciones administrativas como revocación."""
    if not _has_privilege(user, {"admin", "issuer"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requieren privilegios de administrador o emisor",
        )
    return user


def require_issuer_or_internal(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
) -> dict[str, object]:
    """Permite emisión a servicios internos (X-API-KEY) o token KronIAM (RFC 7662) con rol admin/issuer."""
    settings = get_settings()
    valid_keys = [k.strip() for k in settings.INTERNAL_API_KEYS.split(",") if k.strip()]
    is_internal = bool(
        x_api_key and valid_keys and any(hmac.compare_digest(x_api_key.strip(), k) for k in valid_keys)
    )

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        try:
            user = verify_jwt_and_get_payload(token, allow_service_subjects=True)
            if is_internal:
                return user
            subject_type = str(user.get("subject_type") or "user").strip().lower()
            if subject_type in SERVICE_SUBJECT_TYPES:
                raw_scopes = user.get("scopes") or user.get("groups") or []
                scopes = [str(s) for s in raw_scopes] if isinstance(raw_scopes, (list, tuple, set)) else []
                machine_user = AuthUser(
                    user_ref=str(user.get("sub") or "service"),
                    scopes=scopes,
                    subject_type=subject_type,
                )
                if extract_service_identity(machine_user) or _has_privilege(user, {"admin", "issuer"}):
                    return user
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Emisión restringida a cuentas de servicio autorizadas",
                )
            if _has_privilege(user, {"admin", "issuer"}):
                return user
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Emisión restringida a servicios autorizados o administradores",
            )
        except HTTPException:
            if not is_internal:
                raise

    if is_internal:
        return {
            "sub": "internal-service",
            "user_id": "internal-service",
            "groups": ["internal"],
            "scopes": ["internal"],
        }

    if x_api_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="X-API-KEY inválida",
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Falta token Bearer o X-API-KEY válida",
    )
