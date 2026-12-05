"""Keep each future's contract expiry and open interest.

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.add_column(sa.Column("expiry", sa.Float()))
        batch.add_column(sa.Column("open_interest", sa.Float()))


def downgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.drop_column("open_interest")
        batch.drop_column("expiry")
