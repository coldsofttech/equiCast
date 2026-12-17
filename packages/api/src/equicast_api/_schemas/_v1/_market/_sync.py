"""Request and response models for the market data sync."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class MarketSyncStatusResponse(BaseModel):
    state: Literal["idle", "running", "failed"] = Field(
        description="Whether market data is being fetched, or the last run failed."
    )
    done: int = Field(description="Steps finished in the current or last run.", examples=[120])
    total: int = Field(description="Steps the current or last run covers.", examples=[400])
    pending: int = Field(
        description="Steps that are due now, when no run is active.", examples=[0]
    )
    last_completed: datetime | None = Field(
        default=None, description="When a run last finished, if one has."
    )
    error: str = Field(default="", max_length=200, description="Why the last run failed.")
    rate_limited: bool = Field(
        default=False, description="Whether the run is waiting because the vendor limited requests."
    )
    threads: int = Field(
        description="How many fetches run at once; 0 is one after another.", examples=[2]
    )
    max_threads: int = Field(description="The most that `threads` can be.", examples=[8])
    refresh_minutes: int = Field(
        description="Minutes between fetches of the latest prices, shared by every user.",
        examples=[5],
    )


class RefreshMinutesRequest(BaseModel):
    minutes: int = Field(
        ge=1,
        le=1440,
        description="Minutes between fetches of the latest prices.",
        examples=[5],
    )
