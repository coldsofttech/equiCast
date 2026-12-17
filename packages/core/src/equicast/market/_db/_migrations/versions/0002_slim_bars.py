"""Slimmer bars: integer days, no row ids, tiered intraday bars, compressed documents.

Everything in the file can be fetched again, so the affected tables are rebuilt and the sync state
is cleared, which makes the sync fill them afresh.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

_PRICES = ("open", "high", "low", "close", "volume")


def upgrade() -> None:
    op.drop_table("bars")
    op.drop_table("documents")
    op.execute("DELETE FROM sync_state")
    op.create_table(
        "bars_daily",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("day", sa.Integer(), primary_key=True),
        *(sa.Column(name, sa.Float()) for name in _PRICES),
        sqlite_with_rowid=False,
    )
    op.create_table(
        "bars_intraday",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("interval", sa.String(), primary_key=True),
        sa.Column("at", sa.Integer(), primary_key=True),
        *(sa.Column(name, sa.Float()) for name in _PRICES),
        sqlite_with_rowid=False,
    )
    op.create_table(
        "documents",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("dataset", sa.String(), primary_key=True),
        sa.Column("payload", sa.LargeBinary(), nullable=False),
        sa.Column("fetched_at", sa.String(), nullable=False),
    )


def downgrade() -> None:
    raise NotImplementedError("the market database is rebuilt, never downgraded")
