#!/bin/sh
# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

# ===========================================
# Entrypoint del microservicio Auth
# ===========================================
# Tareas al arrancar el contenedor:
#   1. Esperar a que la base de datos esté disponible.
#   2. Ejecutar migraciones (todas las apps del microservicio).
#   3. Recolectar archivos estáticos.
#   4. Crear superusuario inicial si no existe.
#   5. Iniciar servidor Gunicorn.
# ===========================================

set -e

echo "Esperando a que la base de datos esté lista..."
# Espera a que PostgreSQL esté disponible en la red Docker
until nc -z "$POSTGRES_HOST" "$POSTGRES_PORT"; do
  echo "Esperando conexión a Postgres en $POSTGRES_HOST:$POSTGRES_PORT..."
  sleep 2
done

echo "Ejecutando migraciones..."
python manage.py migrate --noinput

echo "Recolectando archivos estáticos..."
python manage.py collectstatic --noinput

# Crear superusuario solo si no existe
echo "Creando superusuario inicial (si no existe)..."
python manage.py shell <<EOF
from django.contrib.auth import get_user_model
User = get_user_model()
import os
username = os.getenv('DJANGO_SUPERUSER_USERNAME')
email = os.getenv('DJANGO_SUPERUSER_EMAIL')
password = os.getenv('DJANGO_SUPERUSER_PASSWORD')
if username and password and email and not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print("Superusuario creado:", username)
else:
    print("ℹ Superusuario ya existe o variables no definidas")
EOF

echo "Iniciando servidor Gunicorn..."
exec gunicorn authproject.wsgi:application --bind 0.0.0.0:8000 --workers 4
