"""An account's headline figures and the breakdown behind them."""

from pydantic import BaseModel, Field


class AccountMetricsResponse(BaseModel):
    """What the account is worth and what it has earned, answered from stored prices."""

    value: float = Field(description="Worth of the holdings and pies in your currency.")
    invested: float = Field(description="What the holdings and pies cost, in your currency.")
    profit: float = Field(description="Value minus invested, in your currency.")
    profit_pct: float = Field(description="Profit as a percentage of what was invested.")
    holdings_count: int = Field(
        description="Distinct symbols held, directly or in a pie, with a quantity above zero."
    )
    income: float = Field(description="Income and dividends received, in your currency.")
    unpriced_count: int = Field(
        description="Positions whose price is not known yet, valued at cost until it arrives."
    )


class MarkResponse(BaseModel):
    """A holding or pie, with its return or weight as a percentage."""

    name: str = Field(examples=["VWRL"])
    pct: float = Field(examples=[12.5])


class AccountMetricDetailsResponse(BaseModel):
    """How the account's holdings are spread and which stand out, from stored prices."""

    pies_count: int = Field(description="How many pies the account has.")
    direct_count: int = Field(description="Holdings kept straight in the account.")
    best: MarkResponse | None = Field(description="The holding with the highest return.")
    worst: MarkResponse | None = Field(
        description="The holding with the lowest return; null with fewer than two."
    )
    best_pie: MarkResponse | None = Field(description="The pie with the highest return.")
    worst_pie: MarkResponse | None = Field(
        description="The pie with the lowest return; null with fewer than two."
    )
    top_weight: MarkResponse | None = Field(
        description="The holding that is the largest share of the account's value."
    )
    realised: float = Field(description="Profit or loss the account's sells locked in.")
    unrealised: float = Field(description="Profit or loss on what is still held.")
    unpriced_count: int = Field(
        description="Positions whose price is not known yet; they are left out of best and worst."
    )
