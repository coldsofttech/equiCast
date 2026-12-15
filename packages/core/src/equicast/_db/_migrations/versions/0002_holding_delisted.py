"""Record whether a holding is delisted.

Revision ID: 0002
Revises: 0001
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "holdings", sa.Column("delisted", sa.Boolean(), nullable=False, server_default="0")
    )
    op.add_column(
        "holdings", sa.Column("delisted_checked", sa.String(), nullable=False, server_default="")
    )


def downgrade() -> None:
    with op.batch_alter_table("holdings") as batch:
        batch.drop_column("delisted_checked")
        batch.drop_column("delisted")
