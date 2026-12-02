# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: MIT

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

    @extend_schema(
        summary="Eliminar/anonimizar cuenta del usuario actual (Derecho de Supresión)",
        description="Anonimiza y desactiva la cuenta autenticada conforme a GDPR Art. 17 y Ley 21.719.",
    )
    def delete(self, request):
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

        user = request.user
        for token in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=token)

        user.username = f"deleted_{user.id}"
        user.email = ""
        user.first_name = ""
        user.last_name = ""
        user.is_active = False
        user.set_unusable_password()
        user.save()
        response = Response({"status": "erased", "user_id": user.id})
        response.delete_cookie("access_token")
        response.delete_cookie("refresh_token")
        return response


class MeExportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Exportar datos de identidad del usuario actual (Portabilidad)",
        description="Devuelve los datos personales de identidad del usuario autenticado en formato JSON.",
    )
    def get(self, request):
        user = request.user
        return Response(
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "date_joined": user.date_joined.isoformat() if user.date_joined else None,
                "groups": list(user.groups.values_list("name", flat=True)),
            }
        )
