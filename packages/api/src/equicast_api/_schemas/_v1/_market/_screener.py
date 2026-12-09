"""Models for ``/api/v1/market/screener``."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ScreenerRowResponse(BaseModel):
    symbol: str = Field(max_length=20, examples=["AAPL"])
    name: str = Field(default="", max_length=200, examples=["Apple Inc."])
    instrument_type: str = Field(max_length=20, examples=["EQUITY"])
    exchange: str = Field(default="", max_length=50, examples=["NMS"])
    region: str = Field(default="", max_length=20, examples=["us"])
    currency: str = Field(default="", max_length=3, examples=["USD"])
    price: float | None = Field(default=None, examples=[225.07])
    change_percent: float | None = Field(
        default=None, description="The day's price change, in percent.", examples=[1.24]
    )
    market_cap_usd: float | None = Field(
        default=None,
        description="Company value, or fund size, in US dollars.",
        examples=[3.4e12],
    )
    pe_ratio: float | None = Field(default=None, examples=[31.2])
    dividend_yield: float | None = Field(default=None, description="In percent.", examples=[0.5])
    icon_url: str | None = Field(
        default=None,
        description="Where to fetch the company icon from this API, once its website is known.",
        examples=["/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com"],
    )
    cagr: float | None = Field(
        default=None, description="Growth per year over the last year, in percent.", examples=[12.4]
    )
    avg_volume: float | None = Field(
        default=None, description="Average daily volume, in units traded.", examples=[48200000]
    )
    volatility: float | None = Field(
        default=None,
        description="How much the price moved over the last year, in percent a year.",
        examples=[18.5],
    )
    expiry: float | None = Field(
        default=None,
        description="When a future's contract expires, in Unix seconds.",
        examples=[1797811200],
    )
    in_scope: bool = Field(
        default=True,
        description=(
            "Whether the user's scope covers it. One that is not keeps its price and day change "
            "but has no website, growth or chart."
        ),
    )
    trend: list[float] = Field(
        default_factory=list,
        max_length=600,
        description=(
            "Weekly closes over the scope's growth years, oldest first, for a small line chart. "
            "Empty until looked up."
        ),
        examples=[[201.5, 204.1, 210.9]],
    )


class ScreenerResponse(BaseModel):
    rows: list[ScreenerRowResponse] = Field(max_length=100)
    total: int = Field(description="How many instruments match in all.", examples=[1284])


class GroupResponse(BaseModel):
    name: str = Field(
        max_length=100,
        description="A sector or industry, as the vendor names it.",
        examples=["Technology"],
    )
    count: int = Field(description="Stocks in it.", examples=[612])


class ExchangeResponse(BaseModel):
    code: str = Field(
        max_length=20, description="The exchange, as the vendor names it.", examples=["NMS"]
    )
    count: int = Field(description="Instruments of the type listed there.", examples=[1276])


class ScreenerStatusResponse(BaseModel):
    state: Literal["idle", "running", "failed"] = Field(
        description="Whether the data is being refreshed, or the last refresh failed."
    )
    done: int = Field(description="Instruments refreshed so far in this refresh.", examples=[400])
    total: int = Field(description="Instruments this refresh covers.", examples=[29000])
    ready: int = Field(description="Instruments that have figures.", examples=[28500])
    last_completed: datetime | None = Field(
        default=None, description="When a refresh last finished, if one has."
    )
    refresh_mode: Literal["daily", "weekly", "manual"] = Field(
        description="When the data refreshes on its own."
    )
    error: str = Field(default="", max_length=200, description="Why the last refresh failed.")
    rate_limited: bool = Field(
        default=False,
        description="Whether the last refresh failed because the vendor limited requests.",
    )
    resume_in: int = Field(
        default=0,
        description=(
            "Seconds left of a pause to stay under the data vendor's request limit; "
            "0 if there is none."
        ),
        examples=[30],
    )
    phase: Literal["prices", "profiles", "waiting"] = Field(
        default="prices",
        description=(
            "Which step a running refresh is on: prices (with sectors and industries), "
            "then websites and growth, or waiting to try again while the vendor limits requests."
        ),
    )
    threads: int = Field(
        default=0,
        description="How many requests to the data vendor run at once; 0 is one after another.",
    )
    max_threads: int = Field(default=1, description="The most that `threads` can be.")
    growth: int = Field(
        default=0,
        description="Instruments that have their one-year growth, which only the scope gets.",
        examples=[3000],
    )
    in_scope: int = Field(
        default=0,
        description=(
            "Instruments with figures that are in the user's scope; all of them when the scope "
            "is everything."
        ),
        examples=[3000],
    )


class ThreadsRequest(BaseModel):
    threads: int = Field(
        ge=0,
        le=1024,
        description="How many requests to the data vendor run at once; 0 is one after another.",
        examples=[4],
    )


class RefreshModeRequest(BaseModel):
    mode: Literal["daily", "weekly", "manual"] = Field(
        description="When the data refreshes on its own."
    )


class TickerRequestResponse(BaseModel):
    url: str = Field(
        max_length=3000,
        description="A prefilled GitHub issue asking for the missing ticker to be added.",
        examples=["https://github.com/coldsofttech/equiCast/issues/new?labels=ticker-missing"],
    )
