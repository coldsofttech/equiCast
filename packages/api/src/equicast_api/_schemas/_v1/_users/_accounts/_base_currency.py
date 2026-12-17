"""The fields of a position that is priced in a currency other than the user's."""

from pydantic import BaseModel, Field


class BaseCurrencyFields(BaseModel):
    """What a position is worth in the currency the market quotes it in."""

    base_currency: str = Field(
        default="",
        description="The currency the market quotes in, when it differs from yours; else empty.",
    )
    base_price: float | None = Field(
        default=None, description="Latest price per unit in the base currency; null if unknown."
    )
    base_average_price: float | None = Field(
        default=None, description="Average price paid per unit in the base currency."
    )
    base_cost: float | None = Field(
        default=None, description="Quantity x average price in the base currency."
    )
    base_approximate: bool = Field(
        default=False,
        description="True when the base cost uses today's exchange rate, not what was paid.",
    )
