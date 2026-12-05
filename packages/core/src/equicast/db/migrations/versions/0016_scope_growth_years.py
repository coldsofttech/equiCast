"""Remember how many years of growth and price chart a user's Screener scope reaches back.

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("scope_growth_years", sa.Integer(), nullable=False, server_default="1")
    )


def downgrade() -> None:
    op.drop_column("users", "scope_growth_years")
