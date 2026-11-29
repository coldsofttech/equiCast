"""Models for ``/api/v1/market``."""

from datetime import datetime

from pydantic import BaseModel, Field


class InstrumentDetailsResponse(BaseModel):
    symbol: str = Field(max_length=20, examples=["AAPL"])
    name: str = Field(default="", max_length=200, examples=["Apple Inc."])
    exchange: str = Field(default="", max_length=50, examples=["NMS"])
    quote_type: str = Field(default="", max_length=50, examples=["EQUITY"])
    isin: str = Field(default="", max_length=12, examples=["US0378331005"])
    tax_domicile: str = Field(
        default="", max_length=2, description="Country code from the ISIN.", examples=["US"]
    )
    website: str = Field(default="", max_length=253, examples=["https://www.apple.com"])
    icon_url: str | None = Field(
        default=None,
        description="Where to fetch the company icon from this API, if it has a website.",
        examples=["/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com"],
    )


class CagrResponse(BaseModel):
    cagr: dict[str, float | None] = Field(
        description="Compound annual growth rate as a fraction, by trailing years. "
        "Null where there is not enough history.",
        examples=[{"1": 0.3327, "5": 0.1894, "10": None}],
    )


class HistoryResponse(BaseModel):
    """Daily prices as parallel lists, oldest first, to keep a long history small."""

    dates: list[str] = Field(description="Trading days, as ISO dates.", examples=[["2026-09-25"]])
    open: list[float] = Field(description="Opening prices.", examples=[[316.98]])
    high: list[float] = Field(description="Highest prices.", examples=[[345.34]])
    low: list[float] = Field(description="Lowest prices.", examples=[[309.9]])
    close: list[float] = Field(description="Closing prices.", examples=[[341.07]])


class OfficerResponse(BaseModel):
    name: str = Field(max_length=200, examples=["Mr. Timothy D. Cook"])
    role: str = Field(max_length=200, examples=["CEO & Director"])


class ProfileResponse(BaseModel):
    description: str = Field(default="", max_length=10000)
    sector: str = Field(default="", max_length=100, examples=["Technology"])
    industry: str = Field(default="", max_length=100, examples=["Consumer Electronics"])
    website: str = Field(default="", max_length=253, examples=["https://www.apple.com"])
    address: str = Field(default="", max_length=300)
    country: str = Field(default="", max_length=100, examples=["United States"])
    region: str = Field(default="", max_length=100)
    employees: int | None = Field(default=None, examples=[150000])
    first_trade_date: str = Field(
        default="",
        max_length=10,
        description="First day the vendor has trading data for, as an ISO date.",
        examples=["1980-12-12"],
    )
    ceos: list[OfficerResponse] = Field(default_factory=list)


class RangeResponse(BaseModel):
    low: float = Field(examples=[243.42])
    high: float = Field(examples=[345.34])


class StatsResponse(BaseModel):
    currency: str = Field(default="", max_length=10, examples=["USD"])
    price: float | None = Field(default=None, examples=[341.07])
    market_cap: float | None = Field(default=None, examples=[4980000000000])
    pe_ratio: float | None = Field(default=None, description="Price over trailing earnings.")
    beta: float | None = Field(default=None, examples=[1.08])
    volatility: float | None = Field(
        default=None, description="Annualised, as a fraction.", examples=[0.245]
    )
    dividend_yield: float | None = Field(
        default=None, description="Annual dividend over price, as a fraction.", examples=[0.0032]
    )
    dividend_rate: float | None = Field(default=None, examples=[1.08])
    dividend_frequency: str | None = Field(default=None, max_length=20, examples=["Quarterly"])
    payout_ratio: float | None = Field(default=None, description="As a fraction.", examples=[0.12])
    forward_pe: float | None = Field(default=None)
    peg_ratio: float | None = Field(default=None)
    price_to_book: float | None = Field(default=None)
    price_to_sales: float | None = Field(default=None)
    ev_to_ebitda: float | None = Field(default=None)
    trailing_eps: float | None = Field(default=None)
    forward_eps: float | None = Field(default=None)
    free_cash_flow_per_share: float | None = Field(default=None)
    gross_margin: float | None = Field(default=None)
    operating_margin: float | None = Field(default=None)
    profit_margin: float | None = Field(default=None)
    return_on_equity: float | None = Field(default=None)
    return_on_assets: float | None = Field(default=None)
    debt_to_equity: float | None = Field(default=None)
    sharpe_ratio: float | None = Field(default=None)
    max_drawdown: float | None = Field(default=None)
    day: RangeResponse | None = Field(default=None, description="Today's low and high.")
    year: RangeResponse | None = Field(default=None, description="52-week low and high.")


class PressureResponse(BaseModel):
    buyers: float | None = Field(
        description="Share of buying pressure over the last year, 0 to 1. Null without history.",
        examples=[0.56],
    )
    sellers: float | None = Field(
        description="Share of selling pressure over the last year, 0 to 1. Null without history.",
        examples=[0.44],
    )


class InstrumentResponse(BaseModel):
    symbol: str = Field(examples=["AAPL"])
    name: str = Field(default="", examples=["Apple Inc."])
    exchange: str = Field(default="", examples=["NASDAQ"])
    instrument_type: str = Field(default="", examples=["Equity"])
    website: str = Field(default="", examples=["https://www.apple.com"])
    icon_url: str | None = Field(
        default=None,
        description="Where to fetch the company icon from this API, if it has a website.",
        examples=["/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com"],
    )


class NewsArticleResponse(BaseModel):
    title: str = Field(max_length=500, examples=["Apple unveils new iPhone"])
    publisher: str = Field(default="", max_length=200, examples=["Reuters"])
    url: str = Field(max_length=2000, description="Link to the full article.")
    published: datetime = Field(description="When the article was published, in UTC.")
    summary: str = Field(default="", max_length=2000)
    image: str = Field(default="", max_length=2000, description="Thumbnail URL, empty if none.")


class NewsResponse(BaseModel):
    articles: list[NewsArticleResponse] = Field(description="Newest first.")
