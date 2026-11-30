"""Create the instruments and meta tables.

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
        "instruments",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("type", sa.String(), nullable=False),
        sa.Column("exchange", sa.String(), nullable=False, server_default=""),
        sa.Column("region", sa.String(), nullable=False, server_default=""),
        sa.Column("currency", sa.String(), nullable=False, server_default=""),
        sa.Column("price", sa.Float()),
        sa.Column("change_percent", sa.Float()),
        sa.Column("market_cap", sa.Float()),
        sa.Column("market_cap_usd", sa.Float()),
        sa.Column("pe_ratio", sa.Float()),
        sa.Column("dividend_yield", sa.Float()),
        sa.Column("avg_volume", sa.Float()),
        sa.Column("fundamentals_at", sa.Float()),
        sa.Column("identity_at", sa.Float()),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("sector", sa.String(), nullable=False, server_default=""),
        sa.Column("industry", sa.String(), nullable=False, server_default=""),
        sa.Column("profiled_at", sa.Float()),
        sa.Column("website", sa.String(), nullable=False, server_default=""),
        sa.Column("cagr", sa.Float()),
        sa.Column("cagr_at", sa.Float()),
        sa.Column("trend", sa.String()),
        sa.Column("updated_at", sa.Float()),
        sa.Column("failed_at", sa.Float()),
    )
    op.create_index("instruments_type_cap", "instruments", ["type", "market_cap_usd"])
    op.create_index("instruments_region", "instruments", ["type", "region"])
    op.create_table(
        "meta",
        sa.Column("key", sa.String(), primary_key=True),
        sa.Column("value", sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("meta")
    op.drop_table("instruments")
