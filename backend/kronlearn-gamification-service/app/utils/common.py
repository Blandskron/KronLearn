# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Utilidades comunes de Gamificación.
"""

from fastapi import HTTPException, status


def ensure_points_delta_nonzero(delta: int) -> None:
    """
    Valida que el delta de puntos no sea 0.
    """
    if delta == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Delta 'points' must be non-zero",
        )
