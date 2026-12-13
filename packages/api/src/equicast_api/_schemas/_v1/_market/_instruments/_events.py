"""Dividends and key events."""

from datetime import date as Day
from typing import Annotated, Literal

from pydantic import BaseModel, Field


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
