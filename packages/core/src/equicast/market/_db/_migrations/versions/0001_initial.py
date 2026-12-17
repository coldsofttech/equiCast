"""Create the market database's tables.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "meta", sa.Column("key", sa.String(), primary_key=True), sa.Column("value", sa.String())
    )
    op.create_table(
        "price_latest",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(), nullable=False, server_default=""),
        sa.Column("previous_close", sa.Float()),
        sa.Column("as_of", sa.String(), nullable=False),
        sa.Column("fetched_at", sa.String(), nullable=False),
    )
    op.create_table(
        "bars",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("interval", sa.String(), primary_key=True),
        sa.Column("at", sa.String(), primary_key=True),
        *(sa.Column(name, sa.Float()) for name in ("open", "high", "low", "close", "adj_close")),
        sa.Column("volume", sa.Float()),
    )
    op.create_table(
        "documents",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("dataset", sa.String(), primary_key=True),
        sa.Column("payload", sa.String(), nullable=False),
        sa.Column("fetched_at", sa.String(), nullable=False),
    )
    op.create_table(
        "sync_state",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("dataset", sa.String(), primary_key=True),
        sa.Column("fetched_at", sa.String()),
        sa.Column("oldest", sa.String()),
        sa.Column("newest", sa.String()),
        sa.Column("failures", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_due", sa.String()),
    )
    op.create_index("ix_sync_state_next_due", "sync_state", ["next_due"])


def downgrade() -> None:
    for table in ("sync_state", "documents", "bars", "price_latest", "meta"):
        op.drop_table(table)
