# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Rutas de health para KronLearn-Core-Notifications-Service.
"""

from fastapi import APIRouter
from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "version": getattr(settings, "VERSION", "1.0.0"),
    }
