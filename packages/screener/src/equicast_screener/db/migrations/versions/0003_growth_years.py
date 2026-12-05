"""Remember how many years back each security's growth and chart reach.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.add_column(sa.Column("cagr_years", sa.Integer()))
    # Everything looked up so far reaches back one year.
    op.execute("UPDATE instruments SET cagr_years = 1 WHERE cagr_at IS NOT NULL")


def downgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.drop_column("cagr_years")
