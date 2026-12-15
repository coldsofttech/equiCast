"""What a client sends to preview, review and commit an import."""

from typing import Annotated

from equicast.imports import MAX_FILE_BYTES
from pydantic import BaseModel, Field


class ImportPreviewRequest(BaseModel):
    source: str = Field(
        max_length=40,
        description=(
            "How to read the file: `average_price` is a CSV of ticker, shares and price, `trades` "
            "is a CSV of dated BUY and SELL rows, `trading212` is the Trading 212 History export, "
            "and `auto` picks one from the header."
        ),
        examples=["auto"],
    )
    content: str = Field(
        max_length=MAX_FILE_BYTES,
        description="The text of the file.",
        examples=["ticker,no_of_shares,average_price\nAAPL,2,100\n"],
    )
    progress_id: str | None = Field(
        default=None,
        pattern=r"^[A-Za-z0-9-]{8,40}$",
        description="An id you make up, to read how far this preview is while it runs.",
    )


_Destinations = dict[Annotated[str, Field(max_length=20)], Annotated[int, Field(ge=0)]]


class ImportCommit(BaseModel):
    destinations: _Destinations = Field(
        default_factory=dict,
        max_length=5000,
        description=(
            "The pie id each symbol goes into instead of the account. A symbol left out, or "
            "given `0`, goes into the account. A symbol new to a pie starts at a 0% target."
        ),
        examples=[{"VUSA.L": 3}],
    )
    progress_id: str | None = Field(
        default=None,
        pattern=r"^[A-Za-z0-9-]{8,40}$",
        description="An id you make up, to read how far this commit is while it runs.",
    )
    tickers: list[Annotated[str, Field(max_length=20)]] | None = Field(
        default=None,
        max_length=5000,
        description=(
            "The symbols to import, as the preview lists them after mapping; leave out to import "
            "every one that has a symbol."
        ),
    )
    mappings: dict[Annotated[str, Field(max_length=40)], Annotated[str, Field(max_length=20)]] = (
        Field(
            default_factory=dict,
            max_length=5000,
            description=(
                "Symbols chosen in review, by the ticker as the file gives it. They replace the "
                "suggestion and are remembered for the next import."
            ),
            examples=[{"VUSA": "VUSA.L"}],
        )
    )


class ImportRemap(BaseModel):
    destinations: _Destinations = Field(
        default_factory=dict,
        max_length=5000,
        description="The pie id each symbol goes into, as for a commit.",
        examples=[{"VUSA.L": 3}],
    )
    mappings: dict[Annotated[str, Field(max_length=40)], Annotated[str, Field(max_length=20)]] = (
        Field(
            default_factory=dict,
            max_length=5000,
            description=(
                "Every symbol chosen so far, by the ticker as the file gives it. They apply over "
                "the suggestions the first preview made."
            ),
            examples=[{"VUSA": "VUSA.L"}],
        )
    )
