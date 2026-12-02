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

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiResponse


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request={"type": "object", "properties": {"refresh": {"type": "string"}}},
        responses={200: OpenApiResponse(description="Sesión cerrada")},
        summary="Cerrar sesión",
        description="Invalida el token refresh proporcionado (en body o cookie).",
    )
    def post(self, request):
        """
        Invalida un refresh token:

        1. Obtiene el token desde el body o cookie.
        2. Lo marca como "blacklist" (no reutilizable).
        3. Devuelve confirmación de cierre de sesión.

        Respuestas:
            - 200: Sesión cerrada con éxito.
            - 400: Token ausente o inválido.
        """
        try:
            refresh_token = request.data.get("refresh") or request.COOKIES.get(
                "refresh_token"
            )
            if not refresh_token:
                return Response(
                    {"error": "No se proporcionó token"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            token = RefreshToken(refresh_token)
            token.blacklist()
            response = Response({"message": "Sesión cerrada"})
            response.delete_cookie("access_token")
            response.delete_cookie("refresh_token")
            return response
        except Exception:
            return Response(
                {"error": "Token inválido"}, status=status.HTTP_400_BAD_REQUEST
            )
