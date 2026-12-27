import os
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
from app.core.config import get_settings

settings = get_settings()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
DEFAULT_PUBLIC_KEY_PATH = os.path.join(BASE_DIR, "keys", "jwt_public.pem")


def get_jwt_public_key():
    """Carga la clave pública RSA desde variable de entorno o archivo local."""
    if settings.JWT_PUBLIC_KEY:
        return serialization.load_pem_public_key(
            settings.JWT_PUBLIC_KEY.encode(), backend=default_backend()
        )

    key_path = settings.JWT_PUBLIC_KEY_PATH or DEFAULT_PUBLIC_KEY_PATH
    if not os.path.isfile(key_path):
        raise RuntimeError(f"No se encontró la clave pública JWT en {key_path}")

    with open(key_path, "rb") as f:
        key_data = f.read()
        return serialization.load_pem_public_key(key_data, backend=default_backend())
