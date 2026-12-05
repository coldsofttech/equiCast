"""Give every user a GUID that names their cache folders.

Revision ID: 0013
Revises: 0012
"""

import uuid

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Added in place: SQLite would rebuild the table for a NOT NULL column and lose the
    # case-insensitive collation of the username.
    op.add_column("users", sa.Column("guid", sa.String(), nullable=True))
    users = sa.table("users", sa.column("id", sa.Integer), sa.column("guid", sa.String))
    connection = op.get_bind()
    for (user_id,) in connection.execute(sa.select(users.c.id)).fetchall():
        connection.execute(
            users.update().where(users.c.id == user_id).values(guid=str(uuid.uuid4()))
        )
    op.create_index("uq_users_guid", "users", ["guid"], unique=True)


def downgrade() -> None:
    op.drop_index("uq_users_guid", table_name="users")
    op.drop_column("users", "guid")
