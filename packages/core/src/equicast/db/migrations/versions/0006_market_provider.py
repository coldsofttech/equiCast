"""Add the market data provider a user chose.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "market_provider", sa.String(), nullable=False, server_default="yahoo_finance"
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "market_provider")
