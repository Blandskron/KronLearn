# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

"""
RefreshView: permite obtener un nuevo access token a partir de un refresh token válido.
Endpoint: POST /auth/refresh/
"""

from rest_framework import status
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.views import TokenRefreshView

from ..cookies import get_cookie_settings, set_auth_cookies
from ..tokens import KronLearnTokenRefreshSerializer


class RefreshView(TokenRefreshView):
    """
    Devuelve un nuevo access token leyendo refresh desde el body o la cookie HttpOnly,
    actualizando claims RBAC y configurando la cookie HttpOnly de forma consistente.
    """

    serializer_class = KronLearnTokenRefreshSerializer
    throttle_scope = "refresh"

    def post(self, request, *args, **kwargs):
        if not isinstance(request.data, dict):
            return Response(
                {"detail": "El cuerpo de la solicitud debe ser un objeto JSON"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        if not data.get("refresh") and data.get("refresh_token"):
            data["refresh"] = data["refresh_token"]

        if not data.get("refresh"):
            cookie_name = get_cookie_settings()["refresh_name"]
            cookie_refresh = request.COOKIES.get(cookie_name)
            if cookie_refresh:
                data["refresh"] = cookie_refresh

        serializer = self.get_serializer(data=data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as exc:
            raise InvalidToken(exc.args[0]) from exc

        validated = dict(serializer.validated_data)
        if "access" in validated:
            validated["access_token"] = validated["access"]
        if "refresh" in validated:
            validated["refresh_token"] = validated["refresh"]

        response = Response(validated, status=status.HTTP_200_OK)
        set_auth_cookies(response, refresh_token=validated.get("refresh"))
        return response
