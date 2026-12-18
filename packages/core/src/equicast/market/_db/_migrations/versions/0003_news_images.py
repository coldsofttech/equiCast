"""Keep news thumbnails, so each is fetched from its site once.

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
    op.create_table(
        "news_images",
        sa.Column("key", sa.String(), primary_key=True),
        sa.Column("content_type", sa.String(), nullable=False),
        sa.Column("image", sa.LargeBinary(), nullable=False),
        sa.Column("fetched_at", sa.String(), nullable=False),
    )
    op.create_index("ix_news_images_fetched_at", "news_images", ["fetched_at"])


def downgrade() -> None:
    op.drop_index("ix_news_images_fetched_at", table_name="news_images")
    op.drop_table("news_images")
