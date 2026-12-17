"""Models for ``/api/v1/users/{user_id}/accounts/{account_id}/pies``."""

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._users._accounts._base_currency import BaseCurrencyFields


class PieCreate(BaseModel):
    name: str = Field(max_length=100, examples=["Tech giants"])
    description: str = Field(default="", max_length=500, description="Optional notes.")
    icon: str | None = Field(
        default=None,
        max_length=100,
        description="Bootstrap icon, such as 'bs:BsBank'.",
        examples=["bs:BsBank"],
    )


class PieUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100, examples=["Tech giants"])
    description: str | None = Field(default=None, max_length=500)
    icon: str | None = Field(
        default=None,
        max_length=100,
        description="Bootstrap icon, such as 'bs:BsBank'. Null clears it.",
    )


class PieAllocation(BaseModel):
    symbol: str = Field(max_length=20, examples=["AAPL"])
    target_pct: float = Field(
        gt=0, le=100, description="Target share of the pie, up to 2 decimals.", examples=[33.33]
    )


class PieAllocationsReplace(BaseModel):
    allocations: list[PieAllocation] = Field(
        max_length=500,
        description="The pie's whole allocation set: empty, or totalling exactly 100%.",
    )


class PieMove(BaseModel):
    symbol: str = Field(max_length=20, examples=["AAPL"])
    percent: float = Field(
        gt=0,
        le=100,
        description="Share of the quantity the source holds now, up to 2 decimals; 100 moves all.",
        examples=[50],
    )


class PieHoldingResponse(BaseCurrencyFields):
    symbol: str
    target_pct: float
    quantity: float
    average_price: float
    price: float | None = Field(default=None, description="Latest price; null if unknown.")
    value: float | None = Field(default=None, description="Quantity x price; null if no price.")
    actual_pct: float | None = Field(
        default=None, description="Share of the pie's total value; null if no price."
    )
    drift_pct: float | None = Field(
        default=None, description="Actual minus target, in percentage points; null if no price."
    )
    delisted: bool = Field(
        default=False,
        description="True when the market has no usable data for the symbol; only a symbol with "
        "no price is checked.",
    )


class PieResponse(BaseModel):
    id: int
    name: str
    description: str = ""
    icon: str | None = None
