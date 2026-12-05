"""Keep what an ETF or fund says about itself: its cost, family, category and launch date.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.add_column(sa.Column("expense_ratio", sa.Float()))
        batch.add_column(sa.Column("fund_family", sa.String(), server_default="", nullable=False))
        batch.add_column(sa.Column("fund_category", sa.String(), server_default="", nullable=False))
        batch.add_column(sa.Column("fund_inception", sa.Float()))
        batch.add_column(sa.Column("fund_at", sa.Float()))


def downgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.drop_column("fund_at")
        batch.drop_column("fund_inception")
        batch.drop_column("fund_category")
        batch.drop_column("fund_family")
        batch.drop_column("expense_ratio")
