# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Vista de usuario actual (`/me`).

Expone un endpoint `GET /me/` que retorna la información del usuario autenticado
según el contexto de la sesión o el token JWT proporcionado.

Detalles:
    - Requiere autenticación (`IsAuthenticated`).
    - Utiliza `UserSerializer` para exponer los campos definidos (id, username, email, etc.).
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from drf_spectacular.utils import extend_schema
from ..serializers import UserSerializer


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: UserSerializer},
        summary="Obtener usuario actual",
        description="Devuelve los datos del usuario autenticado actual.",
    )
    def get(self, request):
        """
        Retorna los datos del usuario autenticado.

        Respuesta:
            - 200: información serializada del usuario actual.
        """
        return Response(UserSerializer(request.user).data)
