"""Tests de seguridad, healthcheck y flujo auth para KRONLEARN-AUTH-SERVICE."""

import os
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient


def _ephemeral_rsa():
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return (
        priv.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ),
        priv.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ),
    )


class AuthServiceTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_endpoint(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_no_hardcoded_superuser_created(self):
        self.assertFalse(User.objects.filter(username="kronlearn").exists())

    def test_register_login_and_me_flow(self):
        priv, pub = _ephemeral_rsa()
        with override_settings(
            SIMPLE_JWT={
                "ALGORITHM": "RS256",
                "SIGNING_KEY": priv,
                "VERIFYING_KEY": pub,
                "ROTATE_REFRESH_TOKENS": True,
                "BLACKLIST_AFTER_ROTATION": True,
                "AUTH_COOKIE_SECURE": False,
            }
        ):
            with patch("accounts.views.register_view.requests.post") as mock_post:
                mock_post.return_value.status_code = 200
                r_reg = self.client.post(
                    "/auth/register/",
                    {"username": "ada", "email": "ada@kronlearn.ai", "password": "StrongPassword123!"},
                    format="json",
                )
            self.assertEqual(r_reg.status_code, 201)

            r_login = self.client.post(
                "/auth/login/",
                {"username": "ada", "password": "StrongPassword123!"},
                format="json",
            )
            self.assertEqual(r_login.status_code, 200)
            access = r_login.json()["access_token"]

            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
            r_me = self.client.get("/auth/me/")
            self.assertEqual(r_me.status_code, 200)
            self.assertEqual(r_me.json()["username"], "ada")

            r_export = self.client.get("/auth/me/export/")
            self.assertEqual(r_export.status_code, 200)
            self.assertEqual(r_export.json()["username"], "ada")
            self.assertEqual(r_export.json()["email"], "ada@kronlearn.ai")

            r_erase = self.client.delete("/auth/me/")
            self.assertEqual(r_erase.status_code, 200)
            self.assertEqual(r_erase.json()["status"], "erased")

            user = User.objects.get(id=r_export.json()["id"])
            self.assertFalse(user.is_active)
            self.assertEqual(user.email, "")
            self.assertTrue(user.username.startswith("deleted_"))
