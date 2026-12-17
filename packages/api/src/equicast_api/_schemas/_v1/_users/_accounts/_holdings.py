"""Models for ``/api/v1/users/{user_id}/accounts/{account_id}/holdings``."""

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._users._accounts._base_currency import BaseCurrencyFields


class HoldingCreate(BaseModel):
    ticker: str = Field(max_length=20, examples=["AAPL"])
    name: str = Field(default="", max_length=253, examples=["Apple Inc."])
    exchange: str = Field(default="", max_length=253, examples=["NASDAQ"])
    instrument_type: str = Field(default="", max_length=253, examples=["Equity"])
    website: str = Field(default="", max_length=253, examples=["https://www.apple.com"])
    quantity: float = Field(default=0, ge=0, description="Number of units held.")
    average_price: float = Field(default=0, ge=0, description="Average price paid per unit.")


class HoldingQuantityResponse(BaseModel):
    ticker: str = Field(examples=["AAPL"])
    quantity: float = Field(description="Number of units held.")


class HoldingResponse(BaseCurrencyFields):
    id: int
    ticker: str
    name: str = ""
    exchange: str = ""
    instrument_type: str = ""
    icon_url: str | None = None
    quantity: float
    average_price: float
    currency: str = Field(
        default="", description="The instrument's currency, when an import recorded it."
    )
    price: float | None = Field(
        default=None, description="Latest price per unit in your currency; null if unknown."
    )
    value: float = Field(
        default=0,
        description="Quantity x price in your currency; the cost while the price is unknown.",
    )
    profit: float = Field(default=0, description="Value minus cost, in your currency.")
    profit_pct: float = Field(default=0, description="Profit as a percentage of cost.")
    delisted: bool = Field(
        default=False,
        description="True when the market has no usable data for the ticker; its price is "
        "unknown and it is valued at cost.",
    )
