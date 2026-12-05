"""Keep each security's beta.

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
    with op.batch_alter_table("instruments") as batch:
        batch.add_column(sa.Column("beta", sa.Float()))


def downgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.drop_column("beta")
