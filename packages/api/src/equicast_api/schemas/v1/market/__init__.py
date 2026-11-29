"""Models for ``/api/v1/market``."""

from pydantic import BaseModel, Field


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

