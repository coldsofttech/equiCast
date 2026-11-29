"""Create the ISIN overrides table.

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
    op.create_table(
        "isin_overrides",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("exchange", sa.String(collation="NOCASE"), nullable=False, server_default=""),
        sa.Column("isin", sa.String(), nullable=False),
        sa.UniqueConstraint("user_id", "ticker", "exchange"),
        sqlite_autoincrement=True,
    )


def downgrade() -> None:
    op.drop_table("isin_overrides")
