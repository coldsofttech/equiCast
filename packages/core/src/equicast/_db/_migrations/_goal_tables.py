"""The goal tables of the initial schema."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


def _create() -> None:
    op.create_table(
        "goals",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("purpose", sa.String(), nullable=False),
        sa.Column("custom_purpose", sa.String(), nullable=False, server_default=""),
        sa.Column("description", sa.String(), nullable=False, server_default=""),
        sa.Column("icon", sa.String(), nullable=True),
        sa.Column("target_amount", sa.Float(), nullable=False),
        sa.Column("target_date", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default="active"),
        sa.Column("achieved_at", sa.String(), nullable=True),
        sa.Column("held_open", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "goal_sources",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("goal_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=True),
        sa.Column("pie_id", sa.Integer(), nullable=True),
        sa.Column("share_type", sa.String(), nullable=False),
        sa.Column("share_value", sa.Float(), nullable=False),
        sa.UniqueConstraint("goal_id", "account_id"),
        sa.UniqueConstraint("goal_id", "pie_id"),
        sa.CheckConstraint("(account_id IS NULL) != (pie_id IS NULL)"),
        sqlite_autoincrement=True,
    )


def _drop() -> None:
    for table in ("goal_sources", "goals"):
        op.drop_table(table)
