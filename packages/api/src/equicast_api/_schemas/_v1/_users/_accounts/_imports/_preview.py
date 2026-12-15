"""What a previewed import would write."""

from pydantic import BaseModel, Field


class ImportPositionResponse(BaseModel):
    ticker: str
    add_quantity: float = Field(description="Shares in the file.")
    add_average_price: float = Field(description="Average price in the file.")
    quantity: float = Field(description="Shares held after the import.")
    average_price: float = Field(description="Average price after the import.")
    existing: bool = Field(description="The account (or the pie) already holds this ticker.")
    pie_id: int = Field(default=0, description="The pie it goes into; `0` is the account.")
    currency: str = Field(
        default="", max_length=10, description="The currency of the file's price, if it gives one."
    )
    fx_rate: float = Field(
        default=1.0,
        description="The rate applied from the price's currency to yours; `1` if not converted.",
    )
    original_price: float = Field(
        default=0.0, description="Average price as the file gives it, in `currency`."
    )


class ImportPieResponse(BaseModel):
    id: int
    name: str = Field(max_length=100)


class ImportInvalidRowResponse(BaseModel):
    row_number: int
    ticker: str | None = None
    reason: str


class ImportTradeResponse(BaseModel):
    row_number: int
    trade_date: str = Field(description="YYYY-MM-DD.")
    ticker: str
    side: str = Field(description="`BUY` or `SELL`.")
    no_of_shares: float
    price: float = Field(description="Price in the instrument's currency.")
    currency: str | None = None
    fx_rate: float | None = None
    fx_rate_date: str | None = Field(
        default=None, description="YYYY-MM-DD of the rate when it was looked up; else null."
    )
    average_price: float = Field(
        description="Price per share in your currency, with a buy's fees; `price` if not converted."
    )
    sdrt: float | None = None
    fx_fee: float | None = None


class ImportInstrumentResponse(BaseModel):
    source_ticker: str = Field(description="The ticker as the file gives it.")
    isin: str | None = None
    currency: str | None = None
    symbol: str | None = Field(
        default=None, description="The market symbol it maps to; null when nothing matched."
    )
    match: str = Field(
        description="Where the symbol came from: `saved`, `isin`, `ticker`, `manual` or `none`."
    )
    candidates: list[str] = Field(
        default_factory=list, description="Other symbols an ISIN lookup found, best first."
    )
    rows: int = Field(description="Rows of the file for this instrument.")
    name: str = Field(default="", description="The symbol's name; empty when not looked up.")
    instrument_type: str = Field(
        default="", description="Such as `Equity` or `ETF`; empty when not looked up."
    )


class ImportCorporateActionResponse(BaseModel):
    row_number: int
    ticker: str
    action: str = Field(description="For example `Stock split open`; it is not applied.")


class ImportPreviewResponse(BaseModel):
    import_id: str = Field(description="Pass to commit; valid for 15 minutes.")
    source: str = Field(description="How the file was read: `average_price` or `trades`.")
    kind: str = Field(description="`positions` for an average-price file, `trades` for trades.")
    positions: list[ImportPositionResponse]
    trades: list[ImportTradeResponse] = Field(
        description="Trades that would be added, in date order; empty for an average-price file."
    )
    duplicates: list[ImportTradeResponse] = Field(
        description="Trades already imported (or repeated in the file), which are skipped."
    )
    invalid_rows: list[ImportInvalidRowResponse] = Field(
        description="Rows that cannot be used, including a sell larger than the quantity held."
    )
    instruments: list[ImportInstrumentResponse] = Field(
        description="The file's instruments and the symbols they map to."
    )
    skipped: dict[str, int] = Field(
        description="Rows that are not trades, counted by the action the file gives them."
    )
    corporate_actions: list[ImportCorporateActionResponse] = Field(
        description="Splits and the like on an imported instrument, which change a share count."
    )
    notes: list[str] = Field(
        default_factory=list,
        description="What the file will do in this account that you might not expect.",
    )
    already_imported: list[str] = Field(
        default_factory=list,
        description=(
            "Tickers of this file that were imported from it earlier; they are left out of the "
            "preview so the rest of the file can be imported."
        ),
    )
    pies: list[ImportPieResponse] = Field(
        default_factory=list, description="The account's pies, which an instrument can go into."
    )
