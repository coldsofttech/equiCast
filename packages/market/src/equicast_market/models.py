"""Market data models."""

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Instrument:
    """A tradable security, such as a stock or an ETF."""

    symbol: str
    name: str = ""
    exchange: str = ""
    instrument_type: str = ""
    website: str = ""


@dataclass(frozen=True)
class InstrumentDetails:
    """The identifying details of one security, as shown on its own page."""

    symbol: str
    name: str = ""
    exchange: str = ""
    quote_type: str = ""
    isin: str = ""
    tax_domicile: str = ""
    website: str = ""


@dataclass(frozen=True)
class PriceBar:
    """One trading day's prices (open, high, low, close) and traded volume."""

    day: date
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class Fundamentals:
    """The figures a vendor reports about one security; any of them may be missing."""

    currency: str = ""
    price: float | None = None
    market_cap: float | None = None
    trailing_eps: float | None = None
    trailing_pe: float | None = None
    forward_pe: float | None = None
    peg_ratio: float | None = None
    price_to_book: float | None = None
    price_to_sales: float | None = None
    ev_to_ebitda: float | None = None
    forward_eps: float | None = None
    free_cash_flow_per_share: float | None = None
    gross_margin: float | None = None
    operating_margin: float | None = None
    profit_margin: float | None = None
    return_on_equity: float | None = None
    return_on_assets: float | None = None
    debt_to_equity: float | None = None
    beta: float | None = None
    dividend_rate: float | None = None
    payout_ratio: float | None = None
    dividends_last_year: int = 0
    day_low: float | None = None
    day_high: float | None = None
    year_low: float | None = None
    year_high: float | None = None


@dataclass(frozen=True)
class Officer:
    """A named executive and their title."""

    name: str
    role: str


@dataclass(frozen=True)
class CompanyProfile:
    """What a vendor says about the company behind a security; any of it may be missing."""

    description: str = ""
    sector: str = ""
    industry: str = ""
    website: str = ""
    address: str = ""
    country: str = ""
    region: str = ""
    employees: int | None = None
    first_trade_date: str = ""
    ceos: tuple[Officer, ...] = ()


@dataclass(frozen=True)
class NewsArticle:
    """A news article about a security; the summary and image may be missing."""

    title: str
    publisher: str
    url: str
    published: datetime
    summary: str = ""
    image: str = ""
