"""Keep each security's one-year volatility.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.add_column(sa.Column("volatility", sa.Float()))


def downgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.drop_column("volatility")
