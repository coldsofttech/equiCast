"""Models for ``/api/v1/users``."""

from typing import Literal

from pydantic import BaseModel, Field

from equicast_api.schemas.v1.auth import RecoveryChoice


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
    default_period: str = "MAX"


class ProfileUpdate(BaseModel):
    username: str = Field(max_length=100)
    first_name: str = Field(default="", max_length=100)
    last_name: str = Field(default="", max_length=100)
    picture: str | None = Field(
        default=None, max_length=1_500_000, description="Profile picture as a data URL, or null."
    )


class SettingsUpdate(BaseModel):
    currency: Literal["GBP", "USD", "EUR", "INR"] = Field(description="Default currency.")
    transaction_type: Literal["average_cost", "per_transaction"] = Field(
        description="How the cost of a holding is worked out."
    )
    tax_residency: Literal["UK"] = Field(description="Country of tax residency.")
    income_tax_band: Literal["basic", "higher", "additional"] = Field(
        description="Income tax band: 20%, 40% or 45%."
    )
    news_days: Literal[7, 14, 30, 60, 90] = Field(
        default=30, description="How many days of news to show on a holding."
    )
    market_provider: Literal["yahoo_finance"] = Field(
        default="yahoo_finance", description="Where market data comes from."
    )
    live_refresh_minutes: int = Field(
        default=5, ge=1, le=60, description="Minutes between live price refreshes."
    )
    default_period: Literal[
        "1D", "1W", "1M", "3M", "6M", "YTD", "1Y", "2Y", "3Y", "5Y", "10Y", "MAX"
    ] = Field(default="MAX", description="The period a price chart opens on.")


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=200, description="The current account password.")
    new_password: str = Field(max_length=200, description="The new account password.")


class RecoveryUpdate(BaseModel):
    recovery: list[RecoveryChoice] = Field(
        min_length=3,
        max_length=3,
        description="One security question and answer from each of the 3 sets.",
    )


class RecoveryStatusResponse(BaseModel):
    questions: list[int] = Field(
        description="Position of the question chosen in each set; empty if none were set."
    )


class AccountDelete(BaseModel):
    password: str = Field(max_length=200, description="The account password, to confirm.")
