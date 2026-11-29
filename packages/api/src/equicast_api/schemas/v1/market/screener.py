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
    phase: Literal["prices", "profiles"] = Field(
        default="prices",
        description="Which step a running refresh is on: prices, then sectors and industries.",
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
