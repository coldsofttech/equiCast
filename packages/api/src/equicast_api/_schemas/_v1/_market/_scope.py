"""Models for the Screener scope under ``/api/v1/users/{user_id}/market/screener/scope``."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

_ScopeField = Literal["type", "region", "exchange", "sector", "industry", "tickers"]
_ScopeValue = Annotated[str, Field(max_length=100, examples=["us"])]


class ScopeRuleModel(BaseModel):
    field: _ScopeField = Field(
        description="What the rule matches on; `tickers` is a list of symbols always included."
    )
    values: list[_ScopeValue] = Field(
        min_length=1,
        max_length=2000,
        description="The rule matches a security that has any of these.",
        examples=[["us", "gb"]],
    )


class ScopeRequest(BaseModel):
    everything: bool = Field(
        default=False, description="Look up every security and ignore the rules."
    )
    rules: list[ScopeRuleModel] = Field(
        default_factory=list,
        max_length=50,
        description="A security is in scope if any rule matches it.",
    )
    limit: int | None = Field(
        default=None,
        ge=1,
        le=1_000_000,
        description="Keep only this many of what the rules match, the largest by market cap.",
        examples=[3000],
    )
    growth_years: int = Field(
        default=1,
        ge=1,
        le=10,
        description="How many years back the growth and the price chart of the scope reach.",
        examples=[1],
    )


class ScopeResponse(ScopeRequest):
    saved: bool = Field(
        description="Whether the user chose this scope; if not, it is the one they start with."
    )


class ScopeValueResponse(BaseModel):
    value: str = Field(max_length=100, examples=["us"])
    count: int = Field(description="Securities that have it.", examples=[8412])


class ScopeFieldResponse(BaseModel):
    field: _ScopeField
    values: list[ScopeValueResponse] = Field(
        max_length=5000, description="Largest first. Empty for `tickers`."
    )


class ScopeOptionsResponse(BaseModel):
    total: int = Field(description="Securities the Screener lists.", examples=[29663])
    details_ready: bool = Field(
        description="Whether the sectors and industries are known, which is after the first prices."
    )
    fields: list[ScopeFieldResponse] = Field(max_length=10)


class ScopeImpactResponse(BaseModel):
    total: int = Field(description="Securities the Screener lists.", examples=[29663])
    in_scope: int = Field(description="Securities the scope covers.", examples=[4200])
    to_download: int = Field(
        description="Of those, the ones whose website, growth and chart are not looked up yet.",
        examples=[1150],
    )
    seconds: int = Field(
        description="About how long looking those up takes, from the speed measured so far.",
        examples=[1200],
    )
