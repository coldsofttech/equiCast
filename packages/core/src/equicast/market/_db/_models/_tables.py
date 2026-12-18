"""The market database's tables. Everything is vendor data keyed by symbol, never by user."""

from sqlalchemy import Boolean, Float, Index, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from equicast.market._db._models._base import _Base


class _MetaTable(_Base):
    """Settings and timestamps of the sync itself, such as its threads."""

    __tablename__ = "meta"

    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[str]


class _PriceTable(_Base):
    """The latest price of a symbol and when the vendor reported it."""

    __tablename__ = "price_latest"

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    price: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String, default="")
    previous_close: Mapped[float | None] = mapped_column(Float)
    as_of: Mapped[str] = mapped_column(String)
    fetched_at: Mapped[str] = mapped_column(String)


class _DailyBarTable(_Base):
    """One day's bar of a symbol; ``day_number`` counts days since 1970-01-01."""

    __tablename__ = "bars_daily"
    __table_args__ = {"sqlite_with_rowid": False}  # noqa: RUF012

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    day_number: Mapped[int] = mapped_column(Integer, primary_key=True)
    open: Mapped[float | None] = mapped_column(Float)
    high: Mapped[float | None] = mapped_column(Float)
    low: Mapped[float | None] = mapped_column(Float)
    close: Mapped[float | None] = mapped_column(Float)
    volume: Mapped[float | None] = mapped_column(Float)


class _IntradayBarTable(_Base):
    """One intraday bar; ``interval`` is ``5m`` or ``1h`` and ``at_epoch_s`` is in Unix seconds."""

    __tablename__ = "bars_intraday"
    __table_args__ = {"sqlite_with_rowid": False}  # noqa: RUF012

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    interval: Mapped[str] = mapped_column(String, primary_key=True)
    at_epoch_s: Mapped[int] = mapped_column(Integer, primary_key=True)
    open: Mapped[float | None] = mapped_column(Float)
    high: Mapped[float | None] = mapped_column(Float)
    low: Mapped[float | None] = mapped_column(Float)
    close: Mapped[float | None] = mapped_column(Float)
    volume: Mapped[float | None] = mapped_column(Float)


class _DocumentTable(_Base):
    """A JSON document of one dataset of a symbol: instrument, fundamentals, news, events..."""

    __tablename__ = "documents"

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    dataset: Mapped[str] = mapped_column(String, primary_key=True)
    payload: Mapped[bytes] = mapped_column(LargeBinary)  # zlib-compressed JSON
    fetched_at: Mapped[str] = mapped_column(String)


class _SyncStateTable(_Base):
    """What was fetched for a symbol's dataset, how far it reaches and when it is due again."""

    __tablename__ = "sync_state"
    __table_args__ = (Index("ix_sync_state_next_due", "next_due"),)

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    dataset: Mapped[str] = mapped_column(String, primary_key=True)
    fetched_at: Mapped[str | None] = mapped_column(String)
    oldest: Mapped[str | None] = mapped_column(String)
    newest: Mapped[str | None] = mapped_column(String)
    failures: Mapped[int] = mapped_column(Integer, default=0)
    next_due: Mapped[str | None] = mapped_column(String)


class _CacheTable(_Base):
    """An answer the vendor gave, kept until ``expires_at`` (Unix seconds; none means for good)."""

    __tablename__ = "cache"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[bytes] = mapped_column(LargeBinary)
    expires_at: Mapped[float | None] = mapped_column(Float)


class _InstrumentTable(_Base):
    """Who a security is (name, exchange, website...), kept until ``expires_at`` (Unix seconds)."""

    __tablename__ = "cache_instruments"
    __table_args__ = (Index("ix_cache_instruments_domain", "domain"),)

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, default="")
    exchange: Mapped[str] = mapped_column(String, default="")
    quote_type: Mapped[str] = mapped_column(String, default="")
    isin: Mapped[str] = mapped_column(String, default="")
    tax_domicile: Mapped[str] = mapped_column(String, default="")
    website: Mapped[str] = mapped_column(String, default="")
    domain: Mapped[str] = mapped_column(String, default="")
    market_cap: Mapped[float | None] = mapped_column(Float)
    fetched_at: Mapped[float] = mapped_column(Float)
    expires_at: Mapped[float] = mapped_column(Float)


class _ProfileTable(_Base):
    """What a company says about itself, kept until ``expires_at`` (Unix seconds)."""

    __tablename__ = "cache_profiles"

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    description: Mapped[str] = mapped_column(String, default="")
    sector: Mapped[str] = mapped_column(String, default="")
    industry: Mapped[str] = mapped_column(String, default="")
    website: Mapped[str] = mapped_column(String, default="")
    address: Mapped[str] = mapped_column(String, default="")
    country: Mapped[str] = mapped_column(String, default="")
    region: Mapped[str] = mapped_column(String, default="")
    employees: Mapped[int | None] = mapped_column(Integer)
    first_trade_date: Mapped[str] = mapped_column(String, default="")
    officers: Mapped[str] = mapped_column(String, default="[]")  # JSON: [{"name", "role"}]
    fetched_at: Mapped[float] = mapped_column(Float)
    expires_at: Mapped[float] = mapped_column(Float)


class _IconTable(_Base):
    """A company icon, shared by every symbol on its domain; ``found`` is false for "no icon"."""

    __tablename__ = "cache_icons"

    domain: Mapped[str] = mapped_column(String, primary_key=True)
    image: Mapped[bytes | None] = mapped_column(LargeBinary)
    found: Mapped[bool] = mapped_column(Boolean, default=True)
    fetched_at: Mapped[float] = mapped_column(Float)
    expires_at: Mapped[float] = mapped_column(Float)


class _NewsImageTable(_Base):
    """A news thumbnail kept by a hash of its address, so a site is asked for it once."""

    __tablename__ = "news_images"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    content_type: Mapped[str] = mapped_column(String)
    image: Mapped[bytes] = mapped_column(LargeBinary)
    fetched_at: Mapped[str] = mapped_column(String, index=True)


class _FundHoldingsTable(_Base):
    """What an ETF or fund holds, kept so sector allocation can look through it."""

    __tablename__ = "fund_holdings"

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    holdings: Mapped[str] = mapped_column(String, default="{}")  # JSON of FundHoldings
    as_of: Mapped[str] = mapped_column(String, default="")
    fetched_at: Mapped[str] = mapped_column(String)
