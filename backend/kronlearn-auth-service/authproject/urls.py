# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Configuración global de URLs para el proyecto `authproject`.

Rutas principales:
    - /admin/ : panel de administración de Django.
    - /auth/  : endpoints del microservicio de autenticación (accounts.urls).
    - /docs/  : documentación de la API (generada con drf-spectacular).

Notas:
    - Se sirven archivos estáticos según la configuración en `settings.py`.
    - Este archivo es el punto de entrada para el enrutamiento global.
"""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


def health_view(_request):
    return JsonResponse({"status": "ok", "service": "kronlearn-auth-service"})


urlpatterns = [
    path("health", health_view),
    path("admin/", admin.site.urls),
    path("auth/", include("accounts.urls")),
    path("docs/", include("docs.urls")),
]

# Configuración para servir archivos estáticos en desarrollo
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
