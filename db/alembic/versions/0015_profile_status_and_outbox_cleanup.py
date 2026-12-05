"""Estado del perfil y limpieza del outbox de perfil.

- ``learner_profiles.status``: ``draft`` (perfil creado, diagnóstico pendiente) o ``diagnosed``. Backfill:
  los perfiles con al menos un escenario respondido pasan a ``diagnosed``; el resto vuelve al diagnóstico.
- Se eliminan los eventos ``profile.*`` de ``outbox_events``: nunca tuvieron consumidor y guardaban copias
  completas del perfil (edad, intereses, perfil cognitivo). El outbox queda solo para ``privacy.*``.
  Esta parte no se revierte en el downgrade (los datos borrados no se recrean).

Revision ID: 0015_profile_status_outbox
Revises: 0014_gamification_privacy_abuse
Create Date: 2026-12-05
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0015_profile_status_outbox"
down_revision: Union[str, Sequence[str], None] = "0014_gamification_privacy_abuse"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("learner_profiles") as batch:
        batch.add_column(sa.Column("status", sa.String(length=16), nullable=False, server_default="draft"))
    op.execute(
        "UPDATE learner_profiles SET status = 'diagnosed' WHERE id IN ("
        "SELECT DISTINCT profile_id FROM diagnostic_scenarios WHERE selected_option IS NOT NULL)"
    )
    op.execute("DELETE FROM outbox_events WHERE event_type LIKE 'profile.%'")


def downgrade() -> None:
    with op.batch_alter_table("learner_profiles") as batch:
        batch.drop_column("status")
