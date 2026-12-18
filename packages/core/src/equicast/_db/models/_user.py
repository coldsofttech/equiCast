"""The ``users`` table."""

from __future__ import annotations

import uuid

from sqlalchemy import LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class UserTable(Base):
    """The ``users`` table."""

    __tablename__ = "users"
    __table_args__ = ({"sqlite_autoincrement": True},)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(collation="NOCASE"), unique=True)
    salt: Mapped[bytes] = mapped_column(LargeBinary)
    password_hash: Mapped[bytes] = mapped_column(LargeBinary)
    first_name: Mapped[str] = mapped_column(default="", server_default="")
    last_name: Mapped[str] = mapped_column(default="", server_default="")
    picture: Mapped[bytes | None] = mapped_column(LargeBinary)
    picture_type: Mapped[str | None]
    currency: Mapped[str] = mapped_column(default="GBP", server_default="GBP")
    transaction_type: Mapped[str] = mapped_column(
        default="average_cost", server_default="average_cost"
    )
    tax_residency: Mapped[str] = mapped_column(default="UK", server_default="UK")
    income_tax_band: Mapped[str] = mapped_column(default="basic", server_default="basic")
    news_days: Mapped[int] = mapped_column(default=30, server_default="30")
    live_refresh_minutes: Mapped[int] = mapped_column(default=5, server_default="5")
    default_period: Mapped[str] = mapped_column(default="1D", server_default="1D")
    market_provider: Mapped[str] = mapped_column(
        default="yahoo_finance", server_default="yahoo_finance"
    )
    guid: Mapped[str] = mapped_column(String, unique=True, default=lambda: str(uuid.uuid4()))
    scope_saved: Mapped[bool] = mapped_column(default=False, server_default="0")
    scope_everything: Mapped[bool] = mapped_column(default=False, server_default="0")
    scope_limit: Mapped[int | None]
    scope_growth_years: Mapped[int] = mapped_column(default=1, server_default="1")
    screener_show_all: Mapped[bool] = mapped_column(default=False, server_default="0")
    risk_view: Mapped[str] = mapped_column(default="single", server_default="single")
    page_size: Mapped[int] = mapped_column(default=10, server_default="25")
    holding_card_style: Mapped[str] = mapped_column(default="normal", server_default="normal")
    dashboard_accounts_sort: Mapped[str] = mapped_column(default="value", server_default="value")
    dashboard_goals_sort: Mapped[str] = mapped_column(default="order", server_default="order")
