"""Models for ``/api/v1/market/instruments``."""

from datetime import date as Day
from datetime import datetime
from typing import Annotated, Literal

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


class IntradayResponse(BaseModel):
    """The last six months of hourly prices as parallel lists, oldest first."""

    times: list[str] = Field(
        description="Bar start times, as ISO date-times with offset.",
        examples=[["2026-11-27T09:30:00-05:00"]],
    )
    open: list[float] = Field(description="Opening prices.", examples=[[344.41]])
    high: list[float] = Field(description="Highest prices.", examples=[[345.0]])
    low: list[float] = Field(description="Lowest prices.", examples=[[343.9]])
    close: list[float] = Field(description="Closing prices.", examples=[[344.8]])
    session_start: datetime | None = Field(
        default=None, description="Start of the latest day's regular session, if known."
    )
    session_end: datetime | None = Field(
        default=None, description="End of the latest day's regular session, if known."
    )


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


class MarketStatusResponse(BaseModel):
    open: bool | None = Field(
        description="Whether the regular trading session is open now. Null if the vendor is silent.",
        examples=[True],
    )


class LiveQuoteResponse(BaseModel):
    price: float | None = Field(
        description="Latest price. Null until the background refresh has fetched it.",
        examples=[358.54],
    )
    previous_close: float | None = Field(
        description="The close before the latest price.", examples=[352.1]
    )
    change_percent: float | None = Field(
        description="Change since the previous close, as a fraction.", examples=[0.018]
    )
    currency: str = Field(default="", max_length=10, examples=["USD"])
    updated: datetime | None = Field(description="When the price was last fetched, in UTC.")


class PressureResponse(BaseModel):
    buyers: float | None = Field(
        description="Share of buying pressure over the last year, 0 to 1. Null without history.",
        examples=[0.56],
    )
    sellers: float | None = Field(
        description="Share of selling pressure over the last year, 0 to 1. Null without history.",
        examples=[0.44],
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


class EarningsEventResponse(BaseModel):
    type: Literal["earnings"] = "earnings"
    date: Day = Field(description="The day the company reports, or is expected to.")
    eps_estimate: float | None = Field(default=None, examples=[1.43])
    reported_eps: float | None = Field(
        default=None, description="Null until the company has reported.", examples=[1.52]
    )
    surprise_pct: float | None = Field(
        default=None,
        description="How far the report beat (positive) or missed (negative) the estimate, "
        "in percentage points.",
        examples=[6.29],
    )


class RatingEventResponse(BaseModel):
    type: Literal["rating"] = "rating"
    date: Day
    firm: str = Field(max_length=200, examples=["Morgan Stanley"])
    action: str = Field(
        default="",
        max_length=50,
        description="What the analyst did: up, down, main (maintained), init, reit.",
        examples=["up"],
    )
    from_grade: str = Field(default="", max_length=100, examples=["Equal-Weight"])
    to_grade: str = Field(default="", max_length=100, examples=["Overweight"])
    price_target_action: str = Field(default="", max_length=50, examples=["Raises"])
    prior_price_target: float | None = Field(default=None, examples=[200.0])
    current_price_target: float | None = Field(default=None, examples=[230.0])


class SplitEventResponse(BaseModel):
    type: Literal["split"] = "split"
    date: Day
    ratio: float = Field(
        description="New shares per old share: 4 is a 4-for-1 split, 0.5 a reverse split.",
        examples=[4.0],
    )


EventResponse = Annotated[
    EarningsEventResponse | RatingEventResponse | SplitEventResponse,
    Field(discriminator="type"),
]


class DividendResponse(BaseModel):
    date: Day = Field(description="Ex-dividend date.")
    amount: float = Field(
        description="Paid per share, in the security's own currency.", examples=[0.25]
    )
    currency: str | None = Field(
        default=None,
        max_length=3,
        description="Currency of the amount; null where the vendor does not say.",
        examples=["USD"],
    )
    converted: float | None = Field(
        default=None,
        description="The amount in the requested currency at the rate on the date; "
        "null where there is no rate.",
        examples=[0.19],
    )
    rate: float | None = Field(
        default=None,
        description="Exchange rate from the security's currency to the requested one, "
        "on that date.",
        examples=[0.76],
    )


class DividendsResponse(BaseModel):
    payments: list[DividendResponse] = Field(description="Oldest first.")


class EventsResponse(BaseModel):
    events: list[EventResponse] = Field(
        description="Oldest first, including earnings yet to be reported."
    )
