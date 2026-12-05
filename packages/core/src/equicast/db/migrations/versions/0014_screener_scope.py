"""Keep each user's Screener scope: the Everything switch, a limit and the include rules.

Revision ID: 0014
Revises: 0013
"""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Added in place, as in 0013, so SQLite does not rebuild the users table.
    op.add_column(
        "users", sa.Column("scope_saved", sa.Boolean(), nullable=False, server_default="0")
    )
    op.add_column(
        "users", sa.Column("scope_everything", sa.Boolean(), nullable=False, server_default="0")
    )
    op.add_column("users", sa.Column("scope_limit", sa.Integer(), nullable=True))
    op.create_table(
        "scope_rules",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("field", sa.String(), nullable=False),
        sa.Column("values", sa.JSON(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_scope_rules_user_id", "scope_rules", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_scope_rules_user_id", table_name="scope_rules")
    op.drop_table("scope_rules")
    op.drop_column("users", "scope_limit")
    op.drop_column("users", "scope_everything")
    op.drop_column("users", "scope_saved")
