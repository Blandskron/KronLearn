"""Claves de prueba compartidas entre conftest.py y los módulos de prueba."""

GAMIFICATION_KEY = "gamification:gam-secret"
CHALLENGES_KEY = "challenges:ch-secret"
PROFILE_KEY = "profile:notif-secret"
LEVELS_KEY = "levels:lp-secret"
UNPREFIXED_KEY = "clave-compartida-sin-prefijo"
LEGACY_IA_TOKEN = "challenges-secret"  # IA_CHALLENGES_TOKEN heredado: ya no se acepta
INTERNAL_API_KEYS = ",".join([GAMIFICATION_KEY, CHALLENGES_KEY, PROFILE_KEY, LEVELS_KEY, UNPREFIXED_KEY])
