"""Notificaciones confiables (auditoría de notifications, Ciclo 2).

1. ``issuer``: servicio que envió el aviso (``unknown`` si su clave no tiene prefijo ``servicio:``).
2. ``idempotency_key`` + índice único ``(issuer, user_ref, idempotency_key)``: reenviar el mismo aviso
   devuelve el existente, así los emisores pueden reintentar. Las filas sin clave no se restringen.
3. ``read_at``: cuándo el destinatario lo marcó como leído.
4. Índice ``(user_ref, is_read, created_at)`` para la bandeja y el conteo de no leídos; reemplaza a
   ``ix_notifications_user_ref``, que queda cubierto por él.
5. ``user_ref`` pasa a ``VARCHAR(128)`` como en el resto del esquema. La migración se detiene antes de
   cambiar nada si algún valor supera ese largo.
6. ``is_read`` y ``created_at`` con valor por defecto en la base de datos.

No destructiva: solo agrega columnas e índices y no modifica filas. El downgrade retira lo agregado
(se pierden ``issuer``, ``idempotency_key`` y ``read_at``) y devuelve ``user_ref`` a ``VARCHAR(255)``.

Revision ID: 0020_notifications_reliability
Revises: 0019_learning_paths_catalog
Create Date: 2026-12-06
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import context, op

revision: str = "0020_notifications_reliability"
down_revision: Union[str, Sequence[str], None] = "0019_learning_paths_catalog"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

USER_REF_LENGTH = 128


def _assert_user_refs_fit() -> None:
    if context.is_offline_mode():
        return
    too_long = op.get_bind().execute(
        sa.text("SELECT COUNT(*) FROM notifications WHERE LENGTH(user_ref) > :limit"), {"limit": USER_REF_LENGTH}
    ).scalar()
    if too_long:
        raise RuntimeError(
            f"{too_long} avisos tienen user_ref de más de {USER_REF_LENGTH} caracteres: revíselos antes de migrar"
        )


def upgrade() -> None:
    _assert_user_refs_fit()
    with op.batch_alter_table("notifications") as batch:
        batch.add_column(sa.Column("issuer", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("idempotency_key", sa.String(length=128), nullable=True))
        batch.add_column(sa.Column("read_at", sa.DateTime(timezone=True), nullable=True))
        batch.alter_column(
            "user_ref",
            existing_type=sa.String(length=255),
            type_=sa.String(length=USER_REF_LENGTH),
            existing_nullable=False,
        )
        batch.alter_column("is_read", existing_type=sa.Boolean(), existing_nullable=False, server_default=sa.false())
        batch.alter_column(
            "created_at",
            existing_type=sa.DateTime(timezone=True),
            existing_nullable=False,
            server_default=sa.func.now(),
        )
    op.drop_index("ix_notifications_user_ref", table_name="notifications")
    op.create_index("ix_notifications_user_read_created", "notifications", ["user_ref", "is_read", "created_at"])
    op.create_index(
        "uq_notifications_issuer_user_idempotency",
        "notifications",
        ["issuer", "user_ref", "idempotency_key"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_notifications_issuer_user_idempotency", table_name="notifications")
    op.drop_index("ix_notifications_user_read_created", table_name="notifications")
    op.create_index("ix_notifications_user_ref", "notifications", ["user_ref"])
    with op.batch_alter_table("notifications") as batch:
        batch.alter_column(
            "created_at", existing_type=sa.DateTime(timezone=True), existing_nullable=False, server_default=None
        )
        batch.alter_column("is_read", existing_type=sa.Boolean(), existing_nullable=False, server_default=None)
        batch.alter_column(
            "user_ref",
            existing_type=sa.String(length=USER_REF_LENGTH),
            type_=sa.String(length=255),
            existing_nullable=False,
        )
        batch.drop_column("read_at")
        batch.drop_column("idempotency_key")
        batch.drop_column("issuer")
