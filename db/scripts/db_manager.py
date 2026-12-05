"""Utilidad CLI de gestión de base de datos (install, rollback, status, export-sql) para KronLearn."""

import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config

DB_ROOT = Path(__file__).resolve().parents[1]


def _alembic_cfg() -> Config:
    cfg = Config(str(DB_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(DB_ROOT / "alembic"))
    return cfg


def export_sql() -> None:
    """Genera SQL auditable (schema_up.sql y schema_down.sql) en db/sql/ usando Alembic offline."""
    sql_dir = DB_ROOT / "sql"
    sql_dir.mkdir(parents=True, exist_ok=True)

    up_file = sql_dir / "schema_up.sql"
    down_file = sql_dir / "schema_down.sql"

    with up_file.open("w", encoding="utf-8") as fh:
        cfg_up = _alembic_cfg()
        cfg_up.output_buffer = fh
        command.upgrade(cfg_up, "head", sql=True)

    with down_file.open("w", encoding="utf-8") as fh:
        cfg_down = _alembic_cfg()
        cfg_down.output_buffer = fh
        command.downgrade(cfg_down, "head:base", sql=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Gestor de migraciones KronLearn (db/)")
    parser.add_argument("action", choices=["install", "rollback", "status", "export-sql"])
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--steps", default="-1", help="Pasos de rollback relativos (por defecto -1)")
    target.add_argument("--target", help="Revisión destino del rollback, por ejemplo `base` o `0011_...`")
    args = parser.parse_args()

    cfg = _alembic_cfg()
    if args.action == "install":
        command.upgrade(cfg, "head")
    elif args.action == "rollback":
        command.downgrade(cfg, args.target or args.steps)
    elif args.action == "status":
        command.current(cfg, verbose=True)
    elif args.action == "export-sql":
        export_sql()


if __name__ == "__main__":
    main()
