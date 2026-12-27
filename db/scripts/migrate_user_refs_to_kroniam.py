"""Migración transaccional e idempotente de ``user_ref`` heredados a ``sub`` de KronIAM.

Uso:
    PYTHONPATH=db DATABASE_URL=postgresql+psycopg://... \\
        python db/scripts/migrate_user_refs_to_kroniam.py --mapping mapping.json --dry-run

    PYTHONPATH=db DATABASE_URL=postgresql+psycopg://... \\
        python db/scripts/migrate_user_refs_to_kroniam.py --mapping mapping.json

Formato de ``mapping.json``:
    [
      {
        "legacy_user_ref": "42",
        "kroniam_sub": "550e8400-e29b-41d4-a716-446655440000",
        "issuer": "https://id.kronlearn.org",
        "organization_id": "11111111-1111-1111-1111-111111111111"
      }
    ]

Garantías:
- Nunca vincula cuentas automáticamente por correo: el mapeo es verificado por un operador.
- Verifica ausencia de colisiones antes de modificar una sola fila.
- Re-llavea atómicamente todas las columnas de referencia de usuario en ``kronlearn_db`` y registra
  el enlace ``(issuer, subject) -> user_ref`` (con ``legacy_user_ref``) en ``user_identities``.
- Idempotente: si un usuario ya fue migrado en ``user_identities``, se omite sin error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Connection

# Todas las tablas y columnas del esquema unificado que almacenan referencias a un usuario.
USER_REF_TARGETS: tuple[tuple[str, str], ...] = (
    ("learner_profiles", "user_ref"),
    ("courses", "user_ref"),
    ("course_blueprints", "user_ref"),
    ("user_activity_progress", "user_ref"),
    ("user_flashcard_progress", "user_ref"),
    ("evaluations", "user_ref"),
    ("evaluation_appeals", "user_ref"),
    ("evaluation_appeals", "reviewer_ref"),
    ("peer_reviews", "reviewer_ref"),
    ("curriculum_reviews", "user_ref"),
    ("user_level_progress", "user_ref"),
    ("level_attempts", "user_ref"),
    ("user_course_completions", "user_ref"),
    ("catalog_courses", "owner_ref"),
    ("catalog_course_versions", "published_by"),
    ("catalog_enrollments", "user_ref"),
    ("certificate_reviews", "user_ref"),
    ("certificate_reviews", "reviewer_ref"),
    ("debate_answers", "user_ref"),
    ("coaching_user_context", "user_ref"),
    ("coaching_interactions", "user_ref"),
    ("challenges", "challenger_ref"),
    ("challenges", "challenged_ref"),
    ("challenge_duel_scores", "user_ref"),
    ("user_points", "user_ref"),
    ("points_award_rejections", "user_ref"),
    ("points_transactions", "user_ref"),
    ("points_transactions", "actor_ref"),
    ("user_streaks", "user_ref"),
    ("user_study_days", "user_ref"),
    ("user_badges", "user_ref"),
    ("notifications", "user_ref"),
    ("certificates", "user_ref"),
    ("certificate_audit_events", "actor_ref"),
    ("consent_records", "user_ref"),
    ("dsar_requests", "user_ref"),
)

# Tablas donde ``user_ref`` es clave única o primaria (requieren verificación previa de colisiones).
UNIQUE_USER_REF_TABLES: tuple[tuple[str, str], ...] = (
    ("learner_profiles", "user_ref"),
    ("coaching_user_context", "user_ref"),
    ("user_points", "user_ref"),
    ("user_streaks", "user_ref"),
)


@dataclass(frozen=True)
class UserMigrationEntry:
    legacy_user_ref: str
    kroniam_sub: str
    issuer: str
    organization_id: str | None = None


def load_mapping(path: Path) -> list[UserMigrationEntry]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("El archivo de mapeo debe ser una lista JSON de objetos")
    entries: list[UserMigrationEntry] = []
    seen_legacy: set[str] = set()
    seen_sub: set[tuple[str, str]] = set()
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"Entrada #{idx} inválida: debe ser un objeto JSON")
        legacy = str(item.get("legacy_user_ref", "")).strip()
        sub = str(item.get("kroniam_sub", "")).strip()
        issuer = str(item.get("issuer", "")).strip().rstrip("/")
        org = item.get("organization_id")
        org_clean = str(org).strip() if org is not None and str(org).strip() else None
        if not legacy or not sub or not issuer:
            raise ValueError(f"Entrada #{idx} incompleta: requiere legacy_user_ref, kroniam_sub e issuer")
        if len(sub) > 128 or len(legacy) > 128:
            raise ValueError(f"Entrada #{idx} excede el límite de 128 caracteres")
        if legacy in seen_legacy:
            raise ValueError(f"legacy_user_ref duplicado en el mapeo: {legacy}")
        if (issuer, sub) in seen_sub:
            raise ValueError(f"(issuer, kroniam_sub) duplicado en el mapeo: ({issuer}, {sub})")
        seen_legacy.add(legacy)
        seen_sub.add((issuer, sub))
        entries.append(
            UserMigrationEntry(
                legacy_user_ref=legacy,
                kroniam_sub=sub,
                issuer=issuer,
                organization_id=org_clean,
            )
        )
    return entries


def migrate_user_refs(
    conn: Connection,
    entries: list[UserMigrationEntry],
    *,
    dry_run: bool = False,
) -> dict[str, object]:
    """Ejecuta la migración de ``user_ref`` sobre ``conn`` (dentro de la transacción del llamador)."""
    existing_tables = set(inspect(conn).get_table_names())
    active_targets = [(t, c) for (t, c) in USER_REF_TARGETS if t in existing_tables]
    has_identities_table = "user_identities" in existing_tables

    migrated_users = 0
    skipped_users = 0
    rows_by_target: dict[str, int] = {}

    for entry in entries:
        if has_identities_table:
            already = conn.execute(
                text(
                    "SELECT user_ref FROM user_identities "
                    "WHERE issuer = :iss AND subject = :sub"
                ),
                {"iss": entry.issuer, "sub": entry.kroniam_sub},
            ).scalar_one_or_none()
            if already == entry.kroniam_sub:
                # Comprobamos si ya no quedan filas heredadas para considerarlo completamente migrado.
                remaining = 0
                for table, column in active_targets:
                    remaining += int(
                        conn.execute(
                            text(f"SELECT COUNT(*) FROM {table} WHERE {column} = :old"),  # noqa: S608  # nosec B608 - constantes internas
                            {"old": entry.legacy_user_ref},
                        ).scalar_one()
                    )
                if remaining == 0:
                    skipped_users += 1
                    continue

        if entry.legacy_user_ref != entry.kroniam_sub:
            # Validación previa de colisiones en tablas de clave única por usuario.
            for table, column in UNIQUE_USER_REF_TABLES:
                if table not in existing_tables:
                    continue
                old_exists = conn.execute(
                    text(f"SELECT COUNT(*) FROM {table} WHERE {column} = :old"),  # noqa: S608  # nosec B608 - constantes internas
                    {"old": entry.legacy_user_ref},
                ).scalar_one()
                new_exists = conn.execute(
                    text(f"SELECT COUNT(*) FROM {table} WHERE {column} = :new"),  # noqa: S608  # nosec B608 - constantes internas
                    {"new": entry.kroniam_sub},
                ).scalar_one()
                if old_exists and new_exists:
                    raise RuntimeError(
                        f"Colisión detectada en {table}.{column}: existen filas tanto para "
                        f"legacy_user_ref={entry.legacy_user_ref!r} como para kroniam_sub={entry.kroniam_sub!r}"
                    )

        for table, column in active_targets:
            count = int(
                conn.execute(
                    text(f"SELECT COUNT(*) FROM {table} WHERE {column} = :old"),  # noqa: S608  # nosec B608 - constantes internas
                    {"old": entry.legacy_user_ref},
                ).scalar_one()
            )
            if count == 0:
                continue
            target_key = f"{table}.{column}"
            rows_by_target[target_key] = rows_by_target.get(target_key, 0) + count
            if not dry_run and entry.legacy_user_ref != entry.kroniam_sub:
                conn.execute(
                    text(f"UPDATE {table} SET {column} = :new WHERE {column} = :old"),  # noqa: S608  # nosec B608 - constantes internas
                    {"new": entry.kroniam_sub, "old": entry.legacy_user_ref},
                )

        if has_identities_table and not dry_run:
            exists = conn.execute(
                text(
                    "SELECT id FROM user_identities WHERE issuer = :iss AND subject = :sub"
                ),
                {"iss": entry.issuer, "sub": entry.kroniam_sub},
            ).scalar_one_or_none()
            now = datetime.now(timezone.utc)
            if exists is None:
                conn.execute(
                    text(
                        "INSERT INTO user_identities "
                        "(id, issuer, subject, user_ref, organization_id, legacy_user_ref, created_at, updated_at) "
                        "VALUES (:id, :iss, :sub, :uref, :org, :legacy, :now, :now)"
                    ),
                    {
                        "id": str(uuid4()),
                        "iss": entry.issuer,
                        "sub": entry.kroniam_sub,
                        "uref": entry.kroniam_sub,
                        "org": entry.organization_id,
                        "legacy": entry.legacy_user_ref,
                        "now": now,
                    },
                )

        migrated_users += 1

    return {
        "dry_run": dry_run,
        "migrated_users": migrated_users,
        "skipped_users": skipped_users,
        "rows_updated": rows_by_target,
        "total_rows_updated": sum(rows_by_target.values()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Migra referencias user_ref heredadas a sub (UUID) de KronIAM en kronlearn_db."
    )
    parser.add_argument("--mapping", required=True, type=Path, help="Ruta al archivo JSON de mapeo verificado.")
    parser.add_argument("--dry-run", action="store_true", help="Muestra los cambios sin escribir en la base.")
    parser.add_argument(
        "--database-url",
        default=os.getenv("DATABASE_URL", ""),
        help="URL SQLAlchemy de kronlearn_db (por defecto $DATABASE_URL).",
    )
    args = parser.parse_args(argv)
    if not args.database_url:
        print("ERROR: define DATABASE_URL o pasa --database-url.", file=sys.stderr)
        return 2

    entries = load_mapping(args.mapping)
    engine = create_engine(args.database_url, future=True)
    with engine.begin() as conn:
        summary = migrate_user_refs(conn, entries, dry_run=args.dry_run)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
