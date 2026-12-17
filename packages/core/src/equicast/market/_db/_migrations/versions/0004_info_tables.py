"""Tables for instrument details, company profiles and company icons, each with its own times.

Icons used to sit in the general ``cache`` table; those rows are dropped and fetched again.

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
    # Cache keys are the repr of (version, kind, subject, ...).
    op.execute("DELETE FROM cache WHERE key LIKE '(%, ''icon'', %'")


def downgrade() -> None:
    raise NotImplementedError("the market database is rebuilt, never downgraded")
