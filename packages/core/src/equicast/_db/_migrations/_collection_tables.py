"""The pie, watchlist and goal tables of the initial schema."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from equicast._db._migrations import _goal_tables


def _create() -> None:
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
    op.create_table(
        "pie_holdings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("pie_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False, server_default="0"),
        sa.Column("average_price", sa.Float(), nullable=False, server_default="0"),
        sa.Column("target_pct", sa.Float(), nullable=False),
        sa.UniqueConstraint("pie_id", "symbol"),
        sa.CheckConstraint("target_pct >= 0 AND target_pct <= 100"),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "watchlists",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("description", sa.String(), nullable=False, server_default=""),
        sa.Column("icon", sa.String(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("pinned", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.UniqueConstraint("user_id", "name"),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "uq_watchlists_default",
        "watchlists",
        ["user_id"],
        unique=True,
        sqlite_where=sa.text("is_default = 1"),
    )
    op.create_table(
        "watchlist_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("watchlist_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(), nullable=False, server_default=""),
        sa.Column("added_at", sa.String(), nullable=False),
        sa.Column("added_price", sa.Float(), nullable=True),
        sa.Column("added_currency", sa.String(), nullable=True),
        sa.UniqueConstraint("watchlist_id", "symbol"),
        sqlite_autoincrement=True,
    )
    _goal_tables._create()


def _drop() -> None:
    _goal_tables._drop()
    for table in ("watchlist_items", "watchlists", "pie_holdings", "pies"):
        op.drop_table(table)
