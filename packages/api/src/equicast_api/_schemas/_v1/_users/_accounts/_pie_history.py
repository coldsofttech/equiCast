"""A pie's value over time, shaped like an instrument's price history."""

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._market._instruments._price import HistoryResponse, IntradayResponse

_UNPRICED = (
    "How many symbols could not be valued yet because their prices are not stored; they are "
    "fetched in the background, so ask again while this is above zero."
)


class PieHistoryResponse(HistoryResponse):
    """The pie's daily value as parallel lists, oldest first.

    `open`, `high`, `low` and `close` all hold the value, in the user's currency, so a chart
    can treat the pie like any other instrument.
    """

    invested: list[float] = Field(
        description="What the shares held that day cost, in the user's currency.",
        examples=[[1200.0]],
    )
    unpriced_count: int = Field(description=_UNPRICED, examples=[0])


class PieIntradayResponse(IntradayResponse):
    """The pie's value at each intraday bar, oldest first, with what its shares cost."""

    invested: list[float] = Field(
        description="What the shares held then cost, in the user's currency.", examples=[[1200.0]]
    )
    unpriced_count: int = Field(description=_UNPRICED, examples=[0])


class PieSummaryResponse(BaseModel):
    """What a pie has locked in and how it moved since the previous close."""

    realised: float = Field(
        description="Profit or loss the pie's sells locked in, in the user's currency.",
        examples=[41.2],
    )
    today_change: float | None = Field(
        description="Change in the pie's value since the previous close, in the user's currency; "
        "null when no holding has two closes.",
        examples=[-1.49],
    )
    today_pct: float | None = Field(
        description="That change as a percentage of the value at the previous close.",
        examples=[-0.28],
    )


class PieTodayResponse(BaseModel):
    """How a pie moved since the previous close."""

    change: float | None = Field(
        description="Change in the pie's value since the previous close, in the user's "
        "currency; null when no holding has two closes.",
        examples=[-1.49],
    )
    pct: float | None = Field(
        description="That change as a percentage of the value at the previous close.",
        examples=[-0.28],
    )


class AccountTodayResponse(BaseModel):
    """How an account moved since the previous close."""

    change: float | None = Field(
        description="Change in the account's value since the previous close, in the user's "
        "currency; null when no holding has two closes.",
        examples=[-1.49],
    )
    pct: float | None = Field(
        description="That change as a percentage of the value at the previous close.",
        examples=[-0.28],
    )


class AccountHistoryResponse(PieHistoryResponse):
    """The account's daily value, from the prices stored so far."""


class AccountIntradayResponse(PieIntradayResponse):
    """The account's intraday value, from the prices stored so far."""
