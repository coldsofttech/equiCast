"""Key figures, growth and buy and sell pressure."""

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._risk import RiskResponse


class CagrResponse(BaseModel):
    cagr: dict[str, float | None] = Field(
        description="Compound annual growth rate as a fraction, by trailing years. "
        "Null where there is not enough history.",
        examples=[{"1": 0.3327, "5": 0.1894, "10": None}],
    )
    pending: bool = Field(
        default=False,
        description="True while the price history is not stored yet, so the rates are empty. "
        "It is fetched in the background; ask again shortly.",
    )


class RangeResponse(BaseModel):
    low: float = Field(examples=[243.42])
    high: float = Field(examples=[345.34])


class StatsResponse(BaseModel):
    currency: str = Field(default="", max_length=10, examples=["USD"])
    price: float | None = Field(default=None, examples=[341.07])
    market_cap: float | None = Field(default=None, examples=[4980000000000])
    pe_ratio: float | None = Field(default=None, description="Price over trailing earnings.")
    beta: float | None = Field(default=None, examples=[1.08])
    volatility: float | None = Field(
        default=None, description="Annualised, as a fraction.", examples=[0.245]
    )
    dividend_yield: float | None = Field(
        default=None, description="Annual dividend over price, as a fraction.", examples=[0.0032]
    )
    dividend_rate: float | None = Field(default=None, examples=[1.08])
    dividend_frequency: str | None = Field(default=None, max_length=20, examples=["Quarterly"])
    payout_ratio: float | None = Field(default=None, description="As a fraction.", examples=[0.12])
    forward_pe: float | None = Field(default=None)
    peg_ratio: float | None = Field(default=None)
    price_to_book: float | None = Field(default=None)
    price_to_sales: float | None = Field(default=None)
    ev_to_ebitda: float | None = Field(default=None)
    trailing_eps: float | None = Field(default=None)
    forward_eps: float | None = Field(default=None)
    free_cash_flow_per_share: float | None = Field(default=None)
    gross_margin: float | None = Field(default=None)
    operating_margin: float | None = Field(default=None)
    profit_margin: float | None = Field(default=None)
    return_on_equity: float | None = Field(default=None)
    return_on_assets: float | None = Field(default=None)
    debt_to_equity: float | None = Field(default=None)
    sharpe_ratio: float | None = Field(default=None)
    max_drawdown: float | None = Field(default=None)
    day: RangeResponse | None = Field(default=None, description="Today's low and high.")
    year: RangeResponse | None = Field(default=None, description="52-week low and high.")
    risk: RiskResponse | None = Field(
        default=None, description="Risk level. Null when its history cannot be fetched."
    )


class PressureResponse(BaseModel):
    buyers: float | None = Field(
        description="Share of buying pressure over the last year, 0 to 1. Null without history.",
        examples=[0.56],
    )
    sellers: float | None = Field(
        description="Share of selling pressure over the last year, 0 to 1. Null without history.",
        examples=[0.44],
    )
