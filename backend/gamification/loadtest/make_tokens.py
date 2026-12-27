"""Genera JWT de prueba (RS256) para los usuarios sembrados por ``seed_leaderboard.sql``.

Usa la clave privada del entorno de pruebas, nunca la de producción. Cada token es de un usuario
distinto para repartir la carga entre muchos usuarios, como en un uso real.

    python make_tokens.py --private-key ../../../keys/jwt_private.pem --count 500 --out tokens.json
"""

import argparse
import json
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt

TOKEN_TYPE = "access"  # noqa: S105  # nosec B105 - tipo de token JWT, no una contraseña


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-key", required=True, type=Path)
    parser.add_argument("--count", type=int, default=500)
    parser.add_argument("--users", type=int, default=100_000, help="Usuarios sembrados (load-1..load-N)")
    parser.add_argument("--hours", type=int, default=2, help="Vigencia de los tokens")
    parser.add_argument("--out", type=Path, default=Path("tokens.json"))
    args = parser.parse_args()

    key = args.private_key.read_text()
    now = datetime.now(timezone.utc)
    users = secrets.SystemRandom().sample(range(1, args.users + 1), k=min(args.count, args.users))
    tokens = [
        jwt.encode(
            {"sub": f"load-{u}", "token_type": TOKEN_TYPE, "iat": now, "exp": now + timedelta(hours=args.hours)},
            key,
            algorithm="RS256",
        )
        for u in users
    ]
    args.out.write_text(json.dumps(tokens))
    print(f"{len(tokens)} tokens en {args.out}")


if __name__ == "__main__":
    main()
