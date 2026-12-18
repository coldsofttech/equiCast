"""Models for ``/api/v1/users/{user_id}/accounts``."""

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._users._accounts._holdings import HoldingResponse


class AccountCreate(BaseModel):
    name: str = Field(max_length=100, examples=["Stocks & Shares ISA"])
    description: str = Field(default="", max_length=500, description="Optional notes.")
    account_type: str = Field(
        max_length=20, description="Code of the account type, from the settings options."
    )
    vendor: str = Field(default="", max_length=100, examples=["Vanguard"])
    icon: str | None = Field(
        default=None,
        max_length=100,
        description="Bootstrap icon, such as 'bs:BsBank'.",
        examples=["bs:BsBank"],
    )


class AccountInfoResponse(BaseModel):
    """An account's own details, with nothing valued."""

    id: int
    name: str
    description: str = ""
    account_type: str
    vendor: str = ""
    icon: str | None = None
    has_transactions: bool = Field(
        default=False, description="Whether the account has at least one transaction."
    )


class AccountResponse(BaseModel):
    id: int
    name: str
    description: str = ""
    account_type: str
    vendor: str = ""
    icon: str | None = None
    value: float = Field(default=0, description="Worth of the holdings and pies in your currency.")
    cost: float = Field(default=0, description="What the holdings and pies cost, in your currency.")
    profit: float = Field(default=0, description="Value minus cost, in your currency.")
    profit_pct: float = Field(default=0, description="Profit as a percentage of cost.")
    unpriced_count: int = Field(
        default=0, description="How many holdings have no latest price yet, so count at cost."
    )
    holdings_count: int = Field(
        default=0, description="How many holdings the account holds, in its pies too."
    )
    pies_count: int = Field(default=0, description="How many pies the account has.")
    today_change: float | None = Field(
        default=None,
        description="Change since the previous close, in your currency. Only with "
        "`include=today`, and null when no holding has a previous close.",
    )
    today_pct: float | None = Field(
        default=None,
        description="That change as a percentage of the value at the previous close. "
        "Only with `include=today`.",
    )


class PiePositionResponse(BaseModel):
    symbol: str
    quantity: float
    average_price: float
    price: float | None = Field(default=None, description="Latest price in your currency.")
    value: float = Field(description="Quantity x price; the cost while the price is unknown.")
    profit: float
    profit_pct: float


class AccountPieResponse(BaseModel):
    id: int
    name: str
    description: str = ""
    icon: str | None = None
    value: float
    cost: float
    profit: float
    profit_pct: float
    holdings: list[PiePositionResponse] = Field(description="What the pie holds, valued.")


class AccountDetailResponse(AccountResponse):
    holdings: list[HoldingResponse] = Field(description="Holdings kept directly in the account.")
    pies: list[AccountPieResponse] = Field(
        description="The account's pies, each with its holdings."
    )


class AccountPageResponse(BaseModel):
    total: int = Field(description="How many accounts the user has, across every page.")
    items: list[AccountResponse] = Field(description="The accounts on this page, oldest first.")


class AccountTotalsResponse(BaseModel):
    value: float = Field(default=0, description="Worth of every account, in your currency.")
    cost: float = Field(default=0, description="What every account cost, in your currency.")
    profit: float = Field(default=0, description="Value minus cost, in your currency.")
    profit_pct: float = Field(default=0, description="Profit as a percentage of cost.")
    unpriced_count: int = Field(
        default=0, description="How many holdings have no latest price yet, so count at cost."
    )
