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

_PRICES = ("open", "high", "low", "close", "volume")


def _bars() -> None:
    op.create_table(
        "bars_daily",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("day_number", sa.Integer(), primary_key=True),
        *(sa.Column(name, sa.Float()) for name in _PRICES),
        sqlite_with_rowid=False,
    )
    op.create_table(
        "bars_intraday",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("interval", sa.String(), primary_key=True),
        sa.Column("at_epoch_s", sa.Integer(), primary_key=True),
        *(sa.Column(name, sa.Float()) for name in _PRICES),
        sqlite_with_rowid=False,
    )


def _sync() -> None:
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
        "documents",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("dataset", sa.String(), primary_key=True),
        sa.Column("payload", sa.LargeBinary(), nullable=False),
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
    op.create_table(
        "fund_holdings",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("holdings", sa.String(), nullable=False),
        sa.Column("as_of", sa.String(), nullable=False),
        sa.Column("fetched_at", sa.String(), nullable=False),
    )


def _cache() -> None:
    op.create_table(
        "cache",
        sa.Column("key", sa.String(), primary_key=True),
        sa.Column("value", sa.LargeBinary(), nullable=False),
        sa.Column("expires_at", sa.Float()),
    )
    op.create_table(
        "cache_instruments",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("exchange", sa.String(), nullable=False),
        sa.Column("quote_type", sa.String(), nullable=False),
        sa.Column("isin", sa.String(), nullable=False),
        sa.Column("tax_domicile", sa.String(), nullable=False),
        sa.Column("website", sa.String(), nullable=False),
        sa.Column("domain", sa.String(), nullable=False),
        sa.Column("fetched_at", sa.Float(), nullable=False),
        sa.Column("expires_at", sa.Float(), nullable=False),
    )
    op.create_index("ix_cache_instruments_domain", "cache_instruments", ["domain"])
    op.create_table(
        "cache_profiles",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("sector", sa.String(), nullable=False),
        sa.Column("industry", sa.String(), nullable=False),
        sa.Column("website", sa.String(), nullable=False),
        sa.Column("address", sa.String(), nullable=False),
        sa.Column("country", sa.String(), nullable=False),
        sa.Column("region", sa.String(), nullable=False),
        sa.Column("employees", sa.Integer()),
        sa.Column("first_trade_date", sa.String(), nullable=False),
        sa.Column("officers", sa.String(), nullable=False),
        sa.Column("fetched_at", sa.Float(), nullable=False),
        sa.Column("expires_at", sa.Float(), nullable=False),
    )
    op.create_table(
        "cache_icons",
        sa.Column("domain", sa.String(), primary_key=True),
        sa.Column("image", sa.LargeBinary()),
        sa.Column("found", sa.Boolean(), nullable=False),
        sa.Column("fetched_at", sa.Float(), nullable=False),
        sa.Column("expires_at", sa.Float(), nullable=False),
    )


def upgrade() -> None:
    _sync()
    _bars()
    _cache()


def downgrade() -> None:
    raise NotImplementedError("the market database is rebuilt, never downgraded")
