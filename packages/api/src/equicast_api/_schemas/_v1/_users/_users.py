"""Models for ``/api/v1/users``."""

from pydantic import BaseModel, Field


class UserResponse(BaseModel):
    id: int
    username: str
    first_name: str = ""
    last_name: str = ""
    picture: str | None = Field(default=None, description="Profile picture as a data URL.")
    currency: str = "GBP"
    transaction_type: str = "average_cost"
    tax_residency: str = "UK"
    income_tax_band: str = "basic"
    news_days: int = 30
    market_provider: str = "yahoo_finance"
    live_refresh_minutes: int = 5
    default_period: str = "1D"
    screener_show_all: bool = Field(
        default=False,
        description="Whether the Screener also lists securities outside the scope.",
    )
    risk_view: str = Field(
        default="single", description="How the risk of a pie or account is shown."
    )
    page_size: int = Field(default=10, description="How many rows a list shows per page.")
    holding_card_style: str = Field(
        default="normal", description="How holding and pie cards are shown: normal or slim."
    )
    dashboard_accounts_sort: str = Field(
        default="value", description="How the Dashboard ranks the accounts it shows."
    )
    dashboard_goals_sort: str = Field(
        default="order", description="How the Dashboard orders the goals it shows."
    )


class ProfileUpdate(BaseModel):
    username: str = Field(max_length=100)
    first_name: str = Field(default="", max_length=100)
    last_name: str = Field(default="", max_length=100)
    picture: str | None = Field(
        default=None, max_length=1_500_000, description="Profile picture as a data URL, or null."
    )


class AccountDelete(BaseModel):
    password: str = Field(max_length=200, description="The account password, to confirm.")
