# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
RefreshView: permite obtener un nuevo access token a partir de un refresh token válido.
Endpoint: POST /auth/refresh/
"""

from rest_framework_simplejwt.views import TokenRefreshView


class RefreshView(TokenRefreshView):
    """
    Devuelve un nuevo access token si el refresh token es válido.
    """

    pass
