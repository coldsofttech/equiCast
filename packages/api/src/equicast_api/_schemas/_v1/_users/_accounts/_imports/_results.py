"""What a committed import wrote, and the record of confirmed imports."""

from typing import Literal

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._users._accounts._imports._preview import (
    ImportInvalidRowResponse,
    ImportPositionResponse,
)


class ImportCommitResponse(BaseModel):
    positions: list[ImportPositionResponse]
    trades_added: int = Field(
        default=0, description="Trades recorded; 0 for an average-price file."
    )
    duplicates_skipped: int = Field(default=0, description="Trades already imported, left out.")
    rejected: list[ImportInvalidRowResponse] = Field(
        default_factory=list, description="Sells left out because they exceeded the quantity held."
    )
    unresolved: list[str] = Field(
        default_factory=list, description="Tickers with no symbol, which were not imported."
    )
    delisted: list[str] = Field(
        default_factory=list,
        description="Imported tickers the market has no usable data for; valued at cost.",
    )


class ImportRunResponse(BaseModel):
    id: int = Field(description="The id of the import.")
    account_id: int = Field(description="The account it was imported into.")
    source: str = Field(description="How the file was read.")
    created_at: str = Field(description="When it was confirmed, as an ISO 8601 timestamp.")
    holdings_count: int = Field(description="How many holdings it set.")
    trades_count: int = Field(description="How many trades it added.")
    total_value: float = Field(description="The imported trades or positions, in your currency.")


class ImportRunPage(BaseModel):
    items: list[ImportRunResponse] = Field(description="The imports on this page.")
    total: int = Field(description="How many imports there are in all.")


class ImportRunHoldingResponse(BaseModel):
    ticker: str = Field(description="The holding's symbol.")
    quantity: float = Field(description="The quantity the import left.")
    average_price: float = Field(description="The average price the import left.")


class ImportRunTradeResponse(BaseModel):
    ticker: str
    trade_date: str
    side: str
    quantity: float
    price: float
    currency: str | None = None
    fx_rate: float | None = None
    fx_rate_date: str | None = None
    sdrt: float | None = None
    fx_fee: float | None = None
    cost_price: float | None = Field(
        default=None, description="What a share cost in your currency, with a buy's fees."
    )
    pie_id: int = Field(description="The pie it belongs to; `0` is the account itself.")


class ImportProgressResponse(BaseModel):
    stage: Literal["reading", "rates", "tickers", "saving"] = Field(
        description="What the preview is looking up, or `saving` while a commit runs.",
        examples=["tickers"],
    )
    done: int = Field(description="Lookups finished in this stage.", examples=[12])
    total: int = Field(description="Lookups in this stage; 0 while reading.", examples=[40])
