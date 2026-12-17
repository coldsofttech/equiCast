"""What an import reads, plans and returns."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog
from equicast.integrations import PROVIDERS

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from typing import IO, Any

    from equicast.imports._ticker_mapping import ImportInstrument
    from equicast.integrations import (
        AveragePriceRow,
        CorporateAction,
        InvalidRow,
        ParseResult,
        TradeRow,
    )


#: Quantities are kept to the same 8 decimals as a quantity moved between a pie and its account.
_QUANTITY_DECIMALS = 8


#: The date a holding's opening balance is given, so it sorts before every real trade.
OPENING_DATE = "0001-01-01"


_OPENING_KEY = "opening"


#: Currencies quoted in a hundredth of a major one, by the major currency and the divisor.
_MINOR_CURRENCIES = {
    code: (item["major"], item["divisor"])
    for code, item in catalog._section("minor_currencies", catalog._MARKET).items()
}


_LIMITS = catalog._section("import_limits", catalog._IMPORTS)

#: Largest file and most rows an import reads.
MAX_FILE_BYTES: int = _LIMITS["max_file_bytes"]


MAX_ROWS: int = _LIMITS["max_rows"]


#: Seconds a preview can be committed for.
_PREVIEW_SECONDS: int = _LIMITS["preview_seconds"]


#: Where a symbol the user typed came from, in ``ImportInstrument.match``.
_MANUAL = "manual"


#: Shown with a trades file in an average-cost account, whose trades become one position.
_AVERAGE_COST_NOTE: str = catalog._section("import_messages", catalog._IMPORTS)["average_cost_note"]


#: Why a positions file is refused in a per-transaction account.
_POSITIONS_REFUSED: str = catalog._section("import_messages", catalog._IMPORTS)["positions_refused"]


@dataclass(frozen=True)
class LedgerEntry:
    """A trade already in the ledger, as the planner needs it."""

    trade_date: str
    side: str
    quantity: float
    price: float


@dataclass(frozen=True)
class PlannedPosition:
    """What an import does to one ticker: the quantity and average price it ends with.

    ``existing`` is true when the account (or the pie) already holds the ticker, so the import
    extends it. ``pie_id`` is the pie it goes into, or ``0`` for the account itself.
    """

    ticker: str
    add_quantity: float
    add_average_price: float
    quantity: float
    average_price: float
    existing: bool
    currency: str = ""
    pie_id: int = 0
    #: The rate applied to the file's price, from its major currency to the default one.
    fx_rate: float = 1.0
    #: The average price as the file gives it, in ``currency``.
    original_price: float = 0.0


@dataclass(frozen=True)
class TradePlan:
    """What a trades file does: the trades to add, those left out, and the positions they leave."""

    trades: list[TradeRow]
    duplicates: list[TradeRow]
    rejected: list[InvalidRow]
    positions: list[PlannedPosition]
    #: ``(ticker, quantity, average_price)`` opening balances to record before the new trades.
    openings: list[tuple[str, float, float]]


_EPSILON = Decimal(10) ** -_QUANTITY_DECIMALS


#: The reader of each import source, by name, for callers that parse a file directly.
_PRESETS: dict[str, Callable[[IO[Any]], ParseResult]] = {
    name: provider.parse for name, provider in PROVIDERS.items()
}


@dataclass(frozen=True)
class ImportPreview:
    """What importing a file would do, before anything is written.

    ``kind`` is ``"positions"`` for an average-price file and ``"trades"`` for a trades file; for
    trades, ``trades`` and ``duplicates`` list what would be added and what is already recorded,
    and a sell that cannot be covered is in ``invalid_rows``. ``instruments`` are the file's
    tickers and the symbols they map to, ``skipped`` counts the rows that are not trades by their
    action, and ``corporate_actions`` are splits and the like on an instrument being imported.
    ``notes`` say what the file will do in this account that the user might not expect, and
    ``already_imported`` are the tickers of the file imported from it earlier, which are left out.
    ``pies`` are the ``(id, name)`` of the account's pies, which an instrument can go into.
    """

    import_id: str
    account_id: int
    source: str
    positions: list[PlannedPosition]
    invalid_rows: list[InvalidRow]
    kind: str = "positions"
    trades: list[TradeRow] = field(default_factory=list)
    duplicates: list[TradeRow] = field(default_factory=list)
    instruments: list[ImportInstrument] = field(default_factory=list)
    skipped: dict[str, int] = field(default_factory=dict)
    corporate_actions: list[CorporateAction] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    already_imported: list[str] = field(default_factory=list)
    pies: list[tuple[int, str]] = field(default_factory=list)


@dataclass(frozen=True)
class ImportResult:
    """What a commit wrote: the positions set, and for trades the entries added or left out.

    ``unresolved`` are the broker tickers that had no symbol, so they were not imported.
    ``account_id`` is the account the import went into. ``matched`` are the file's instruments
    that ended with a symbol and have an ISIN.
    """

    positions: list[PlannedPosition]
    trades_added: int = 0
    duplicates_skipped: int = 0
    rejected: list[InvalidRow] = field(default_factory=list)
    unresolved: list[str] = field(default_factory=list)
    account_id: int = 0
    matched: list[ImportInstrument] = field(default_factory=list)


@dataclass(frozen=True)
class _Pending:
    user_id: int
    account_id: int
    source: str
    file_hash: str
    row_count: int
    rows: Sequence[AveragePriceRow | TradeRow]
    instruments: list[ImportInstrument]
    invalid: list[InvalidRow]
    skipped: dict[str, int]
    corporate_actions: list[CorporateAction]
    already_imported: list[str]
    expires: float
    #: The rate found for each currency of an average-price file when it was previewed.
    rates: dict[str, float] = field(default_factory=dict)
