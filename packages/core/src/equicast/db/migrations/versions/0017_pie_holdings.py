"""Create the pie_holdings table.

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pie_holdings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("pie_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False, server_default="0"),
        sa.Column("average_price", sa.Float(), nullable=False, server_default="0"),
        sa.Column("target_pct", sa.Float(), nullable=False),
        sa.UniqueConstraint("pie_id", "symbol"),
        sa.CheckConstraint("target_pct >= 0 AND target_pct <= 100"),
        sqlite_autoincrement=True,
    )


def downgrade() -> None:
    op.drop_table("pie_holdings")
