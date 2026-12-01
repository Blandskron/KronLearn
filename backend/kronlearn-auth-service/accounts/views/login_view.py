# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Vista de inicio de sesión (Login).

Expone un endpoint `POST /login/` que permite autenticar a un usuario
mediante credenciales (username y password). Si la autenticación es exitosa,
se devuelven los tokens JWT de acceso y refresh, junto con la información básica del usuario.

Detalles:
    - Permite acceso anónimo (`AllowAny`) para que usuarios no autenticados puedan iniciar sesión.
    - Utiliza `django.contrib.auth.authenticate()` para validar credenciales.
    - Genera tokens JWT mediante `rest_framework_simplejwt.tokens.RefreshToken`.
    - Configura cookies `HttpOnly` con los tokens (prevención de XSS).
"""

from django.conf import settings
from django.contrib.auth import authenticate
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiResponse
from ..serializers import LoginSerializer, UserSerializer


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=LoginSerializer,
        responses={200: OpenApiResponse(description="Inicio de sesión exitoso")},
        summary="Iniciar sesión",
    )
    def post(self, request):
        """
        Procesa el inicio de sesión:
        1. Valida credenciales con `LoginSerializer`.
        2. Autentica usuario con `authenticate()`.
        3. Genera tokens JWT (access y refresh).
        4. Devuelve información del usuario + tokens en body y cookies.
        """
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if user is not None:
            refresh = RefreshToken.for_user(user)
            access = str(refresh.access_token)

            response = Response(
                {
                    "user": UserSerializer(user).data,
                    "access_token": access,
                    "refresh_token": str(refresh),
                },
                status=status.HTTP_200_OK,
            )

            cookie_secure = settings.SIMPLE_JWT.get("AUTH_COOKIE_SECURE", not settings.DEBUG)
            response.set_cookie(
                "access_token", access, httponly=True, samesite="Strict", secure=cookie_secure
            )
            response.set_cookie(
                "refresh_token",
                str(refresh),
                httponly=True,
                samesite="Strict",
                secure=cookie_secure,
            )

            return response

        return Response(
            {"detail": "Credenciales inválidas"}, status=status.HTTP_401_UNAUTHORIZED
        )
