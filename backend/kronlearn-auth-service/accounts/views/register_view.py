# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Vista de registro de usuarios (`/register`).

Expone un endpoint `POST /register/` que permite crear un nuevo usuario
de forma pública (sin autenticación requerida) y lo asigna automáticamente
al grupo `user`.

Detalles:
    - Acceso público (`AllowAny`).
    - Valida los datos de entrada mediante `RegisterSerializer`.
    - Asigna el grupo "user" automáticamente.
    - Devuelve la representación del usuario recién creado con `UserSerializer`.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from drf_spectacular.utils import extend_schema, OpenApiResponse
from django.contrib.auth.models import Group
from ..serializers import RegisterSerializer, UserSerializer
import os
import requests


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=RegisterSerializer,
        responses={201: OpenApiResponse(description="Usuario creado correctamente")},
        summary="Registrar nuevo usuario",
        description=(
            "Registra un nuevo usuario y lo asigna automáticamente al grupo 'user'. "
            "No requiere autenticación previa."
        ),
    )
    def post(self, request):
        """
        Procesa el registro de un nuevo usuario.

        Flujo:
            1. Valida los datos de entrada con `RegisterSerializer`.
            2. Crea el usuario y lo asigna al grupo 'user'.
            3. Devuelve los datos del nuevo usuario.

        Respuestas:
            - 201: Usuario creado correctamente.
            - 400: Datos inválidos.
        """
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()

            try:
                user_group, _ = Group.objects.get_or_create(name="user")
                user.groups.add(user_group)
            except Exception as e:
                print(f"[WARN] No se pudo asignar grupo 'user': {e}")

            # Enviar notificación de bienvenida (no bloqueante)
            try:
                notifications_url = os.getenv("NOTIFICATIONS_URL", "http://notifications:8005")
                api_key = os.getenv("IA_AUTH_TOKEN", "")
                payload = {
                    "user_ref": str(user.id),
                    "type": "system",
                    "payload": {
                        "username": user.username,
                        "message": f"¡Bienvenido/a a KronLearn, {user.username}! 🎉"
                    }
                }
                headers = {"X-API-KEY": api_key}
                requests.post(
                    f"{notifications_url}/api/v1/notifications/send",
                    json=payload,
                    headers=headers,
                    timeout=3
                )
                print(f"[INFO] Notificación de bienvenida enviada al usuario {user.id}")
            except Exception as e:
                print(f"[WARN] Error al enviar notificación de bienvenida: {e}")

            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
