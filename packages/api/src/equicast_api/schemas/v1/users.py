"""Models for ``/api/v1/users``."""

from typing import Literal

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


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=200, description="The current account password.")
    new_password: str = Field(max_length=200, description="The new account password.")


class AccountDelete(BaseModel):
    password: str = Field(max_length=200, description="The account password, to confirm.")
