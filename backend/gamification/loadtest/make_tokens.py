"""Genera tokens opacos de prueba para los usuarios sembrados por ``seed_leaderboard.sql``.

Produce ``tokens.json`` (lista de tokens opacos para k6) y ``tokens_map.json`` (mapa ``token -> sub``
para registrar en un stub RFC 7662 local durante pruebas de carga aisladas sin tocar producción).

    python make_tokens.py --count 500 --out tokens.json
"""

import argparse
import json
import secrets
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=500)
    parser.add_argument("--users", type=int, default=100_000, help="Usuarios sembrados (load-1..load-N)")
    parser.add_argument("--out", type=Path, default=Path("tokens.json"))
    parser.add_argument("--map-out", type=Path, default=Path("tokens_map.json"))
    args = parser.parse_args()

    users = secrets.SystemRandom().sample(range(1, args.users + 1), k=min(args.count, args.users))
    mapping = {f"kroniam_load_{secrets.token_urlsafe(24)}": f"load-{u}" for u in users}
    args.out.write_text(json.dumps(list(mapping.keys())), encoding="utf-8")
    args.map_out.write_text(json.dumps(mapping), encoding="utf-8")
    print(f"{len(mapping)} tokens opacos en {args.out} (mapa en {args.map_out})")


if __name__ == "__main__":
    main()
