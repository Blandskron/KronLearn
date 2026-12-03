# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

"""
Vista de cierre de sesión (Logout).

Expone un endpoint `POST /logout/` que invalida el token de refresh JWT,
evitando su uso posterior para generar nuevos tokens de acceso.

Detalles:
    - Solo usuarios autenticados (`IsAuthenticated`) pueden cerrar sesión.
    - Acepta el token refresh desde el body o desde las cookies.
    - Usa la funcionalidad de `blacklist` de SimpleJWT para invalidar el token.
"""

import logging

from rest_framework import permissions, status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiResponse

from ..cookies import clear_auth_cookies, get_cookie_settings

logger = logging.getLogger(__name__)


class LogoutView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request={"type": "object", "properties": {"refresh": {"type": "string"}}},
        responses={
            200: OpenApiResponse(description="Sesión cerrada"),
            400: OpenApiResponse(description="Token ausente o inválido"),
            401: OpenApiResponse(description="No autenticado"),
            403: OpenApiResponse(description="Token pertenece a otro usuario"),
        },
        summary="Cerrar sesión",
        description="Invalida el token refresh proporcionado (en body o cookie HttpOnly).",
    )
    def post(self, request):
        """
        Invalida un refresh token verificando pertenencia al usuario autenticado
        y permitiendo cierre de sesión incluso si el access token expiró.
        """
        auth_user = None
        if request.META.get("HTTP_AUTHORIZATION"):
            try:
                auth_result = JWTAuthentication().authenticate(request)
                if auth_result is not None:
                    auth_user = auth_result[0]
            except (AuthenticationFailed, InvalidToken, TokenError):
                auth_user = None

        cookie_name = get_cookie_settings()["refresh_name"]
        body_refresh = None
        if isinstance(request.data, dict):
            body_refresh = request.data.get("refresh") or request.data.get("refresh_token")
        cookie_refresh = request.COOKIES.get(cookie_name)
        refresh_token = body_refresh or cookie_refresh

        if not refresh_token:
            if auth_user is None:
                return Response(
                    {"detail": "Se requiere autenticación o token refresh"},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            return Response(
                {"detail": "No se proporcionó token"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)
            token_user_id = token.get(api_settings.USER_ID_CLAIM)
            if auth_user is not None and str(token_user_id) != str(auth_user.id):
                return Response(
                    {"detail": "El token no pertenece al usuario autenticado"},
                    status=status.HTTP_403_FORBIDDEN,
                )
            token.blacklist()
        except (TokenError, InvalidToken) as exc:
            logger.warning("Intento de logout con refresh token inválido: %s", exc)
            return Response(
                {"detail": "Token inválido"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = Response({"message": "Sesión cerrada"}, status=status.HTTP_200_OK)
        clear_auth_cookies(response)
        return response
