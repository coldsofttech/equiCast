"""Requests and responses for watchlists."""

from typing import Annotated

from pydantic import BaseModel, Field

_Symbol = Annotated[str, Field(max_length=32, examples=["AAPL"])]
_Id = Annotated[int, Field(ge=1, examples=[1])]


class WatchlistDetails(BaseModel):
    """The details of a new watchlist."""

    name: str = Field(max_length=100, description="Unique per user.", examples=["Tech"])
    description: str = Field(default="", max_length=500, description="Optional notes.")
    icon: str | None = Field(default=None, max_length=100, examples=["bs:BsStar"])


class WatchlistChanges(BaseModel):
    """The details to change; those left out stay as they are."""

    name: str | None = Field(default=None, max_length=100, examples=["Tech"])
    description: str | None = Field(default=None, max_length=500, description="Optional notes.")
    icon: str | None = Field(default=None, max_length=100, examples=["bs:BsStar"])


class WatchlistResponse(BaseModel):
    """A watchlist."""

    id: int
    name: str
    description: str
    icon: str | None
    position: int
    is_default: bool
    pinned: bool
    created_at: str
    updated_at: str
    item_count: int


class WatchlistOrder(BaseModel):
    """Every watchlist id, in the order wanted."""

    ids: list[_Id] = Field(description="Each watchlist id once.")


class ItemResponse(BaseModel):
    """A symbol in a watchlist."""

    symbol: str
    position: int
    note: str
    added_at: str
    added_price: float | None = Field(description="The price when added, as the market quoted it.")
    added_currency: str | None


class SymbolList(BaseModel):
    """One or more symbols."""

    symbols: list[_Symbol] = Field(description="Ticker symbols.")


class ItemsAdd(SymbolList):
    """Symbols to add, to the default watchlist unless others are named."""

    watchlist_ids: list[_Id] | None = Field(default=None, description="The watchlists to add to.")


class SkippedResponse(BaseModel):
    """The symbols a watchlist already had, which were left as they were."""

    watchlist_id: int
    symbols: list[str]


class NoteChange(BaseModel):
    """The note to keep with a symbol."""

    note: str = Field(max_length=1000, description="Empty to clear it.", examples=["Wait"])


class ItemsSend(SymbolList):
    """Symbols to move or copy to another watchlist."""

    target_id: _Id = Field(description="The watchlist to move or copy to.")


class WatchlistQuoteResponse(BaseModel):
    """The latest figures of a watched symbol; anything not known yet is null."""

    symbol: str
    name: str
    currency: str = Field(description="The user's currency, of the price, cap and 52-week range.")
    price: float | None
    base_currency: str = Field(description="The market's currency; empty if it is the user's.")
    base_price: float | None
    change_day_pct: float | None
    change_1w_pct: float | None
    change_1m_pct: float | None
    change_1y_pct: float | None
    market_cap: float | None
    pe_ratio: float | None
    dividend_yield: float | None
    week52_low: float | None
    week52_high: float | None
    trend: list[float] = Field(description="Weekly closes over the last year, oldest first.")
    history_pending: bool = Field(description="The chart has not been downloaded yet.")
    ex_dividend_date: str = Field(
        default="", description="When it next goes ex-dividend, as YYYY-MM-DD.", max_length=10
    )
    instrument_type: str
    icon_url: str | None = Field(description="The company icon, if there is one.")
    since_added_pct: float | None


class BuiltInResponse(BaseModel):
    """A list equiCast makes itself."""

    key: str = Field(description="Which built-in list.", examples=["holdings"], max_length=32)
    item_count: int | None = Field(
        description="How many securities it holds, where known without working it out.",
        examples=[12],
    )
    limit: int | None = Field(
        description="The most rows it holds, where it is capped.", examples=[25]
    )
    pro_locked: bool = Field(
        default=False, description="True when the list needs a licensed add-on."
    )
