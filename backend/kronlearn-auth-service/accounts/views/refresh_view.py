# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

"""
RefreshView: permite obtener un nuevo access token a partir de un refresh token válido.
Endpoint: POST /auth/refresh/
"""

from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.views import TokenRefreshView


class RefreshView(TokenRefreshView):
    """
    Devuelve un nuevo access token leyendo refresh desde el body o la cookie HttpOnly,
    y actualiza las cookies HttpOnly si corresponde.
    """

    def post(self, request, *args, **kwargs):
        data = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        if not data.get("refresh"):
            cookie_refresh = request.COOKIES.get("refresh_token")
            if cookie_refresh:
                data["refresh"] = cookie_refresh

        serializer = self.get_serializer(data=data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as exc:
            raise InvalidToken(exc.args[0]) from exc

        validated = serializer.validated_data
        response = Response(validated, status=status.HTTP_200_OK)
        secure_cookie = not settings.DEBUG
        if "access" in validated:
            response.set_cookie(
                key="access_token",
                value=validated["access"],
                httponly=True,
                secure=secure_cookie,
                samesite="Lax",
            )
        if "refresh" in validated:
            response.set_cookie(
                key="refresh_token",
                value=validated["refresh"],
                httponly=True,
                secure=secure_cookie,
                samesite="Lax",
            )
        return response
