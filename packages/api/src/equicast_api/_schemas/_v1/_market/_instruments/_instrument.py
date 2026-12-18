"""Instrument details and company profile."""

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


class InstrumentBatchResponse(BaseModel):
    instruments: list[InstrumentDetailsResponse] = Field(
        description="The instruments found, in the order asked. A symbol with no match is left out."
    )
