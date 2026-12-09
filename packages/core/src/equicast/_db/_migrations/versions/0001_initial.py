"""Create the initial schema.

Revision ID: 0001
Revises:
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("guid", sa.String(), nullable=True),
        sa.Column("username", sa.String(collation="NOCASE"), nullable=False, unique=True),
        sa.Column("salt", sa.LargeBinary(), nullable=False),
        sa.Column("password_hash", sa.LargeBinary(), nullable=False),
        sa.Column("first_name", sa.String(), nullable=False, server_default=""),
        sa.Column("last_name", sa.String(), nullable=False, server_default=""),
        sa.Column("picture", sa.LargeBinary()),
        sa.Column("picture_type", sa.String()),
        sa.Column("currency", sa.String(), nullable=False, server_default="GBP"),
        sa.Column("transaction_type", sa.String(), nullable=False, server_default="average_cost"),
        sa.Column("tax_residency", sa.String(), nullable=False, server_default="UK"),
        sa.Column("income_tax_band", sa.String(), nullable=False, server_default="basic"),
        sa.Column("news_days", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("market_provider", sa.String(), nullable=False, server_default="yahoo_finance"),
        sa.Column("live_refresh_minutes", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("default_period", sa.String(), nullable=False, server_default="MAX"),
        sa.Column("scope_saved", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("scope_everything", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("scope_limit", sa.Integer(), nullable=True),
        sa.Column("screener_show_all", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("scope_growth_years", sa.Integer(), nullable=False, server_default="1"),
        sqlite_autoincrement=True,
    )
    op.create_index("uq_users_guid", "users", ["guid"], unique=True)
    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("account_type", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False, server_default=""),
        sa.Column("vendor", sa.String(), nullable=False, server_default=""),
        sa.Column("icon", sa.String()),
        sa.UniqueConstraint("user_id", "name"),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "holdings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("name", sa.String(), nullable=False, server_default=""),
        sa.Column("quantity", sa.Float(), nullable=False, server_default="0"),
        sa.Column("average_price", sa.Float(), nullable=False, server_default="0"),
        sa.Column("exchange", sa.String(), nullable=False, server_default=""),
        sa.Column("instrument_type", sa.String(), nullable=False, server_default=""),
        sa.Column("website", sa.String(), nullable=False, server_default=""),
        sa.Column("currency", sa.String(), nullable=False, server_default=""),
        sa.Column("imported_on", sa.String(), nullable=False, server_default=""),
        sa.Column("fx_rate", sa.Float(), nullable=False, server_default="1"),
        sa.UniqueConstraint("account_id", "ticker", name="uq_holdings_account_id_ticker"),
        sqlite_autoincrement=True,
    )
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
        "isin_overrides",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("exchange", sa.String(collation="NOCASE"), nullable=False, server_default=""),
        sa.Column("isin", sa.String(), nullable=False),
        sa.UniqueConstraint("user_id", "ticker", "exchange"),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "password_history",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("salt", sa.LargeBinary(), nullable=False),
        sa.Column("password_hash", sa.LargeBinary(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "recovery_answers",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("question_set", sa.Integer(), nullable=False),
        sa.Column("question", sa.Integer(), nullable=False),
        sa.Column("salt", sa.LargeBinary(), nullable=False),
        sa.Column("answer_hash", sa.LargeBinary(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(), primary_key=True),
        sa.Column("value", sa.String(), nullable=False),
    )
    op.create_table(
        "scope_rules",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("field", sa.String(), nullable=False),
        sa.Column("values", sa.JSON(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_scope_rules_user_id", "scope_rules", ["user_id"])
    op.create_table(
        "import_batches",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("file_hash", sa.String(), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.UniqueConstraint("account_id", "source", "file_hash"),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "import_batch_tickers",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.UniqueConstraint("batch_id", "ticker"),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "import_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("holdings_count", sa.Integer(), nullable=False),
        sa.Column("trades_count", sa.Integer(), nullable=False),
        sa.Column("total_value", sa.Float(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "import_run_holdings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("average_price", sa.Float(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=True),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("trade_date", sa.String(), nullable=False),
        sa.Column("side", sa.String(), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(), nullable=True),
        sa.Column("fx_rate", sa.Float(), nullable=True),
        sa.Column("sdrt", sa.Float(), nullable=True),
        sa.Column("fx_fee", sa.Float(), nullable=True),
        sa.Column("dedup_key", sa.String(), nullable=False),
        sa.Column("cost_price", sa.Float(), nullable=True),
        sa.Column("pie_id", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fx_rate_date", sa.String(), nullable=True),
        sa.Column("run_id", sa.Integer(), nullable=True),
        sa.Column("edited_at", sa.String(), nullable=True),
        sa.Column("deleted_at", sa.String(), nullable=True),
        sa.UniqueConstraint("account_id", "ticker", "dedup_key"),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "transaction_edits",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("transaction_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("changed_at", sa.String(), nullable=False),
        sa.Column("trade_date", sa.String(), nullable=False),
        sa.Column("side", sa.String(), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("fx_rate", sa.Float(), nullable=True),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "ticker_mappings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("source_ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("isin", sa.String(collation="NOCASE"), nullable=False, server_default=""),
        sa.Column("symbol", sa.String(), nullable=False),
        sa.Column("exchange", sa.String(), nullable=False, server_default=""),
        sa.Column("currency", sa.String(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.UniqueConstraint("user_id", "source", "source_ticker", "isin"),
        sqlite_autoincrement=True,
    )


def downgrade() -> None:
    for table in (
        "ticker_mappings",
        "transaction_edits",
        "transactions",
        "import_run_holdings",
        "import_runs",
        "import_batch_tickers",
        "import_batches",
        "scope_rules",
        "app_settings",
        "recovery_answers",
        "password_history",
        "isin_overrides",
        "pie_holdings",
        "pies",
        "holdings",
        "accounts",
        "users",
    ):
        op.drop_table(table)
