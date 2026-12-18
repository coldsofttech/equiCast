"""Models for the settings of ``/api/v1/users``."""

from typing import Any, Literal

from equicast.choices import (
    CURRENCY_CODES,
    INCOME_TAX_BAND_CODES,
    MARKET_PROVIDERS,
    MAX_LIVE_REFRESH_MINUTES,
    MIN_LIVE_REFRESH_MINUTES,
    NEWS_DAY_VALUES,
    PAGE_SIZES,
    PRICE_PERIOD_CODES,
    TAX_RESIDENCY_CODES,
    TRANSACTION_TYPE_CODES,
)
from pydantic import BaseModel, Field, field_validator


def _enum(values: tuple[Any, ...]) -> dict[str, Any]:
    """List the allowed values in the OpenAPI document; the validator below enforces them."""
    return {"enum": list(values)}


_CHOICES: dict[str, tuple[Any, ...]] = {
    "currency": CURRENCY_CODES,
    "transaction_type": TRANSACTION_TYPE_CODES,
    "tax_residency": TAX_RESIDENCY_CODES,
    "income_tax_band": INCOME_TAX_BAND_CODES,
    "news_days": NEWS_DAY_VALUES,
    "market_provider": MARKET_PROVIDERS,
    "default_period": PRICE_PERIOD_CODES,
    "page_size": PAGE_SIZES,
}


class SettingsUpdate(BaseModel):
    currency: str = Field(
        max_length=10, description="Default currency.", json_schema_extra=_enum(CURRENCY_CODES)
    )
    transaction_type: str = Field(
        max_length=30,
        description="How the cost of a holding is worked out.",
        json_schema_extra=_enum(TRANSACTION_TYPE_CODES),
    )
    tax_residency: str = Field(
        max_length=10,
        description="Country of tax residency.",
        json_schema_extra=_enum(TAX_RESIDENCY_CODES),
    )
    income_tax_band: str = Field(
        max_length=20,
        description="Income tax band: 20%, 40% or 45%.",
        json_schema_extra=_enum(INCOME_TAX_BAND_CODES),
    )
    news_days: int = Field(
        default=30,
        description="How many days of news to show on a holding.",
        json_schema_extra=_enum(NEWS_DAY_VALUES),
    )
    market_provider: str = Field(
        default="yahoo_finance",
        max_length=30,
        description="Where market data comes from.",
        json_schema_extra=_enum(MARKET_PROVIDERS),
    )
    live_refresh_minutes: int = Field(
        default=5,
        ge=MIN_LIVE_REFRESH_MINUTES,
        le=MAX_LIVE_REFRESH_MINUTES,
        deprecated=True,
        description=(
            "Deprecated and ignored: the refresh interval is now one app-wide setting, "
            "`/market/sync/refresh-minutes`."
        ),
    )
    default_period: str = Field(
        default="1D",
        max_length=10,
        description="The period a price chart opens on.",
        json_schema_extra=_enum(PRICE_PERIOD_CODES),
    )

    screener_show_all: bool | None = Field(
        default=None,
        description=(
            "Whether the Screener also lists securities outside the scope, which have a price "
            "only. Left out, the stored choice is kept."
        ),
    )

    page_size: int | None = Field(
        default=None,
        description="How many rows a list shows per page. Left out, the stored choice is kept.",
        json_schema_extra=_enum(PAGE_SIZES),
    )

    holding_card_style: Literal["normal", "slim"] | None = Field(
        default=None,
        description=(
            "How holding and pie cards are shown: full cards, or one slim row each. "
            "Left out, the stored choice is kept."
        ),
    )

    dashboard_accounts_sort: (
        Literal[
            "value",
            "invested",
            "profit",
            "loss",
            "return_best",
            "return_worst",
            "day_change",
            "holdings",
        ]
        | None
    ) = Field(
        default=None,
        description=(
            "How the Dashboard ranks the accounts it shows: by value, invested amount, profit, "
            "loss, best or worst return, today's change or number of holdings. "
            "Left out, the stored choice is kept."
        ),
    )

    dashboard_goals_sort: (
        Literal["order", "percent_high", "percent_low", "date_earliest", "date_latest"] | None
    ) = Field(
        default=None,
        description=(
            "How the Dashboard orders the goals it shows: your own order, highest or lowest "
            "percent complete, or earliest or latest target date. "
            "Left out, the stored choice is kept."
        ),
    )

    risk_view: Literal["single", "composition"] | None = Field(
        default=None,
        description=(
            "How the risk of a pie or account is shown: one level, or the value by level "
            "(Pro). Left out, the stored choice is kept."
        ),
    )

    @field_validator(*_CHOICES)
    @classmethod
    def _one_of_the_choices(cls, value: Any, info: Any) -> Any:
        allowed = _CHOICES[info.field_name]
        if value is not None and value not in allowed:
            raise ValueError(f"must be one of {', '.join(map(str, allowed))}")
        return value
