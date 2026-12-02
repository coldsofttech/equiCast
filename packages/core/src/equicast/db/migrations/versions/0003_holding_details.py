"""Add instrument details to holdings, make quantity and price optional, one ticker per account.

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
    with op.batch_alter_table("holdings") as batch:
        batch.add_column(sa.Column("exchange", sa.String(), nullable=False, server_default=""))
        batch.add_column(
            sa.Column("instrument_type", sa.String(), nullable=False, server_default="")
        )
        batch.add_column(sa.Column("website", sa.String(), nullable=False, server_default=""))
        batch.alter_column("quantity", existing_type=sa.Float(), server_default="0")
        batch.alter_column("average_price", existing_type=sa.Float(), server_default="0")
        batch.create_unique_constraint("uq_holdings_account_id_ticker", ["account_id", "ticker"])


def downgrade() -> None:
    with op.batch_alter_table("holdings") as batch:
        batch.drop_constraint("uq_holdings_account_id_ticker", type_="unique")
        batch.alter_column("average_price", existing_type=sa.Float(), server_default=None)
        batch.alter_column("quantity", existing_type=sa.Float(), server_default=None)
        batch.drop_column("website")
        batch.drop_column("instrument_type")
        batch.drop_column("exchange")
