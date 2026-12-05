"""Privacidad entre servicios: endpoints ARCO internos y verificación de consentimientos."""

from kronlearn_shared.privacy.consent import ConsentChecker

from kronlearn_shared.privacy.internal_router import (
    MAX_USER_REF_LENGTH,
    PrivacyErasureResult,
    create_internal_privacy_router,
)

__all__ = ["ConsentChecker", "MAX_USER_REF_LENGTH", "PrivacyErasureResult", "create_internal_privacy_router"]
