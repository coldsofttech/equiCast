"""Models for ``/api/v1/users/{user_id}/isin``."""

from pydantic import BaseModel, Field


class IsinResponse(BaseModel):
    isin: str | None = Field(
        default=None,
        max_length=12,
        description="Null when nobody knows it.",
        examples=["IE00B3RBWM25"],
    )
    source: str | None = Field(
        default=None,
        description="Where it came from: user, community or provider. Null when unknown.",
        examples=["community"],
    )
    report_url: str | None = Field(
        default=None,
        max_length=8000,
        description="A prefilled GitHub issue asking the community for it, when it is missing.",
    )


class IsinOverride(BaseModel):
    isin: str = Field(max_length=12, examples=["IE00B3RBWM25"])
    exchange: str = Field(default="", max_length=20, examples=["LSE"])
    report: bool = Field(
        default=False,
        description="Also return a prefilled GitHub issue suggesting this ISIN to the community.",
    )
    name: str = Field(default="", max_length=200, description="Used in the report.")
    instrument_type: str = Field(default="", max_length=50, description="Used in the report.")


class CommunityRefreshResponse(BaseModel):
    updated: bool = Field(description="Whether a newer community list was stored.")
