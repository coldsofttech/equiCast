"""The ``instruments`` table."""

from sqlalchemy import Index, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column

from equicast.screener._db._models._base import _Base


class _InstrumentTable(_Base):
    """The ``instruments`` table: every known security with the figures last fetched for it."""

    __tablename__ = "instruments"
    __table_args__ = (
        Index("instruments_type_cap", "type", "market_cap_usd"),
        Index("instruments_region", "type", "region"),
    )

    symbol: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    type: Mapped[str]
    exchange: Mapped[str] = mapped_column(server_default="")
    region: Mapped[str] = mapped_column(server_default="")
    currency: Mapped[str] = mapped_column(server_default="")
    price: Mapped[float | None]
    change_percent: Mapped[float | None]
    market_cap: Mapped[float | None]
    market_cap_usd: Mapped[float | None]
    pe_ratio: Mapped[float | None]
    dividend_yield: Mapped[float | None]
    avg_volume: Mapped[float | None]
    fundamentals_at: Mapped[float | None]
    identity_at: Mapped[float | None]
    is_primary: Mapped[bool] = mapped_column(server_default="1")
    sector: Mapped[str] = mapped_column(server_default="")
    industry: Mapped[str] = mapped_column(server_default="")
    profiled_at: Mapped[float | None]
    website: Mapped[str] = mapped_column(server_default="")
    cagr: Mapped[float | None]
    cagr_at: Mapped[float | None]
    cagr_years: Mapped[int | None]  # how many years back ``cagr`` and ``chart`` reach
    # The weekly closes in the compact form of ``equicast.screener._store._chart``; empty bytes mean
    # a history too short to draw, none that it was never looked up.
    # What an ETF or fund says about itself (``fund_at`` is when it was last looked up).
    expense_ratio: Mapped[float | None]  # percent a year
    fund_family: Mapped[str] = mapped_column(server_default="")
    fund_category: Mapped[str] = mapped_column(server_default="")
    fund_inception: Mapped[float | None]  # Unix seconds
    fund_at: Mapped[float | None]
    beta: Mapped[float | None]  # 5-year for a stock, 3-year for an ETF or fund
    volatility: Mapped[float | None]  # percent a year, over the last year
    volume_24h: Mapped[float | None]  # a cryptocurrency's volume over the last day
    circulating_supply: Mapped[float | None]  # a cryptocurrency's coins in circulation
    expiry: Mapped[float | None]  # a future's contract expiry, Unix seconds
    open_interest: Mapped[float | None]  # a future's open contracts
    chart: Mapped[bytes | None] = mapped_column(LargeBinary)
    updated_at: Mapped[float | None]
    failed_at: Mapped[float | None]
