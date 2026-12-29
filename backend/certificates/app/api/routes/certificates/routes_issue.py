from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from fastapi.security import HTTPAuthorizationCredentials
from kronlearn_shared.security import verify_internal_caller
from kronlearn_shared.security.kroniam import _bearer_scheme
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_admin_user, require_issuer_or_internal
from app.core.config import get_settings
from app.schemas.certificate import CertificateCreate, CertificatePublic, CertificateRevokeRequest
from app.services.certificate_service import (
    erase_user_certificates_service,
    issue_certificate,
    list_user_certificates,
    revoke_certificate_service,
)

router = APIRouter()


def _extract_user_ref(user) -> str:
    if isinstance(user, dict):
        val = user.get("sub") or user.get("user_id") or user.get("uid")
    else:
        val = getattr(user, "sub", None) or getattr(user, "user_id", None) or getattr(user, "uid", None)
    if not val:
        raise HTTPException(status_code=401, detail="Token inválido: falta identificador de usuario")
    return str(val)


@router.post("/", response_model=CertificatePublic, status_code=status.HTTP_201_CREATED)
def issue_certificate_route(
    body: CertificateCreate,
    response: Response,
    db: Session = Depends(get_db),
    user=Depends(require_issuer_or_internal),
):
    """Emitir un nuevo certificado (restringido a servicios internos o administradores)."""
    caller_ref = _extract_user_ref(user)
    target_user_ref = (body.user_ref or "").strip() or caller_ref
    if target_user_ref == "internal-service":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="user_ref del estudiante es obligatorio en llamadas internas sin JWT de usuario",
        )
    dto, created = issue_certificate(db, body, user_ref=target_user_ref, actor_ref=caller_ref)
    if not created:
        response.status_code = status.HTTP_200_OK
    return dto


@router.post("/{code}/revoke", response_model=CertificatePublic)
def revoke_certificate_route(
    code: str,
    body: CertificateRevokeRequest,
    db: Session = Depends(get_db),
    user=Depends(require_admin_user),
):
    """Revoca un certificado emitido por su código único (solo administradores)."""
    actor_ref = _extract_user_ref(user)
    return revoke_certificate_service(db, code, reason=body.reason, actor_ref=actor_ref)


@router.get("/me", response_model=list[CertificatePublic])
@router.get("/user/me", response_model=list[CertificatePublic], deprecated=True)
def get_my_certificates(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retorna todos los certificados emitidos para el usuario autenticado."""
    user_ref = _extract_user_ref(user)
    return list_user_certificates(db, user_ref=user_ref, limit=limit, offset=offset)


@router.post("/internal/erasure/{user_ref}")
def erase_user_certificates_route(
    user_ref: str,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    x_api_key: str | None = Header(default=None, alias="X-API-KEY"),
    db: Session = Depends(get_db),
):
    """Endpoint interno (cuenta de servicio KronIAM o X-API-KEY) para anonimizar PII en certificados (GDPR Art. 17)."""
    settings = get_settings()
    verify_internal_caller(
        x_api_key=x_api_key,
        credentials=credentials,
        valid_keys=settings.INTERNAL_API_KEYS,
        kroniam_config={
            "server_url": settings.KRONIAM_SERVER_URL,
            "client_id": settings.KRONIAM_API_CLIENT_ID,
            "client_secret": settings.KRONIAM_API_CLIENT_SECRET,
            "resource": settings.KRONIAM_RESOURCE,
            "issuer": settings.KRONIAM_ISSUER or None,
            "allowed_organizations": settings.KRONIAM_ALLOWED_ORGANIZATIONS,
            "admin_subs": settings.KRONIAM_ADMIN_SUBS,
        },
    )
    return erase_user_certificates_service(db, user_ref=user_ref)
