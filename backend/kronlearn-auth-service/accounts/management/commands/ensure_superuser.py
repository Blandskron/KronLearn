import os
import secrets

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Crea o actualiza un superusuario de desarrollo/pruebas y lo asigna al grupo admin."

    def handle(self, *args, **options):
        username = os.getenv("KRONLEARN_ADMIN_USER") or os.getenv("DJANGO_SUPERUSER_USERNAME") or "admin_kron"
        email = os.getenv("KRONLEARN_ADMIN_EMAIL") or os.getenv("DJANGO_SUPERUSER_EMAIL") or "admin@kronlearn.local"
        password = os.getenv("KRONLEARN_ADMIN_PASSWORD") or os.getenv("DJANGO_SUPERUSER_PASSWORD") or ""
        generated = False
        if not password:
            password = secrets.token_urlsafe(12) + "!A1"
            generated = True

        user, created = User.objects.get_or_create(username=username, defaults={"email": email})
        user.email = email
        user.is_superuser = True
        user.is_staff = True
        user.is_active = True
        user.set_password(password)
        user.save()

        admin_group, _ = Group.objects.get_or_create(name="admin")
        user.groups.add(admin_group)

        action = "creado" if created else "actualizado"
        self.stdout.write(self.style.SUCCESS(f"Superusuario {action}: {username} (grupo: admin)"))
        if generated:
            self.stdout.write(f"Password generado: {password}")
