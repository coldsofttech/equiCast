"""Create the pies table.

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
        "pies",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("description", sa.String(), nullable=False, server_default=""),
        sa.Column("icon", sa.String(), nullable=True),
        sa.UniqueConstraint("account_id", "name"),
        sqlite_autoincrement=True,
    )


def downgrade() -> None:
    op.drop_table("pies")
