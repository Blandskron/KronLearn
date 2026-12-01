"""
Exporta las dependencias de seguridad comunes para que los endpoints
puedan importar desde app.core.security sin acoplarse a la estructura interna.
"""

from .auth import get_current_user, require_admin_scope, TokenUser
from .ia_keys import verify_service_api_key

__all__ = [
    "get_current_user",
    "require_admin_scope",
    "TokenUser",
    "verify_service_api_key",
]
