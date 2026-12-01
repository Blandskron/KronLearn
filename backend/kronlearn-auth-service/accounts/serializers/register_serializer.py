# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

"""
Serializer de registro de usuarios.

Este serializer permite crear un nuevo usuario en el sistema y asignarle
automáticamente el rol base `user` mediante el modelo `Group` de Django.

Campos expuestos:
    - username: identificador único del usuario.
    - password: contraseña (solo escritura, nunca expuesta en respuesta).
    - email: correo electrónico asociado al usuario.

Notas de seguridad:
    - La contraseña se marca como `write_only` para evitar filtrados en respuestas.
    - Se utiliza `create_user()` en lugar de `create()` para garantizar que la
      contraseña quede encriptada correctamente.
    - Los roles se gestionan mediante `django.contrib.auth.models.Group`.
"""

from rest_framework import serializers
from django.contrib.auth.models import User, Group


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "password", "email"]

    def create(self, validated_data):
        """
        Crea un nuevo usuario con los datos validados
        y lo asigna automáticamente al grupo 'user'.
        """
        user = User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
            email=validated_data.get("email", ""),
        )

        group, _ = Group.objects.get_or_create(name="user")
        user.groups.add(group)

        return user
