"""Keep each cryptocurrency's volume over the last day and its circulating supply.

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.add_column(sa.Column("volume_24h", sa.Float()))
        batch.add_column(sa.Column("circulating_supply", sa.Float()))


def downgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.drop_column("circulating_supply")
        batch.drop_column("volume_24h")
