"""Add the default price series period to users.

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("default_period", sa.String(), nullable=False, server_default="MAX"),
    )


def downgrade() -> None:
    op.drop_column("users", "default_period")
