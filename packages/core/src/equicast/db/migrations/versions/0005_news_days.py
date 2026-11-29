"""Add the number of days of news a user wants to see.

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("news_days", sa.Integer(), nullable=False, server_default="30")
    )


def downgrade() -> None:
    op.drop_column("users", "news_days")
