"""The Trading 212 History export."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.integrations._reading import (
    clean,
    currency,
    is_blank,
    normalise_header,
    positive,
    read,
    require,
)
from equicast.integrations._trading212 import _actions

if TYPE_CHECKING:
    from typing import IO, Any

    from equicast.integrations._models import ParseResult


def _lenient(value: str | None) -> float | None:
    """Read a fee: blank, ``Not available`` and other text are no fee, and a sign is ignored."""
    from equicast.integrations._number import _to_decimal

    text = clean(value)
    if text is None:
        return None
    try:
        number = _to_decimal(text)
    except ValueError:
        return None
    return float(abs(number)) if number.is_finite() else None


def _fx_rate(value: str | None) -> float | None:
    """Return the rate from the instrument's currency to the default currency.

    The export gives the rate the other way round (default currency to the instrument's), so it is
    inverted here and nowhere else. A blank, ``Not available`` or zero rate is no rate.
    """
    rate = _lenient(value)
    return 1 / rate if rate else None


def _trade_date(value: str | None) -> str:
    from datetime import date

    text = clean(value)
    try:
        return date.fromisoformat((text or "")[:10]).isoformat()
    except ValueError:
        raise ValueError(f"time {text!r} is not a date") from None


def parse_trading212(file: IO[Any]) -> ParseResult:
    """Read the buys and sells of a Trading 212 History export.

    Every other row (deposits, withdrawals, dividends, interest, currency conversions) is skipped
    and counted by its action, and a split, spin-off or similar is also listed as a corporate
    action, because it changes a share count the import cannot see. A buy or sell whose data
    cannot be used, such as a price of ``0E-10`` left by a corporate action, is an invalid row and
    never stops the file. ``ISIN``, ``Name`` and the fee columns are used when present.

    Raises:
        ImportParseError: If the file is not UTF-8 or a required column is missing.
    """
    from equicast.integrations._config import _load
    from equicast.integrations._errors import ImportParseError
    from equicast.integrations._models import (
        CorporateAction,
        InvalidRow,
        ParseResult,
        TradeRow,
    )

    columns = _load()["trading212"]["columns"]
    names = columns["names"]
    reader = read(file)
    present = normalise_header(reader)
    require(present, tuple(names[key] for key in columns["required"]))
    time_column = next((name for name in columns["time"] if name in present), None)
    if time_column is None:
        raise ImportParseError(f"missing required column(s): {columns['time'][0]}")

    rows: list[TradeRow] = []
    invalid: list[InvalidRow] = []
    skipped: dict[str, int] = {}
    corporate: list[CorporateAction] = []
    for number, row in enumerate(reader, start=2):  # the header is row 1
        if is_blank(row):
            continue
        action = clean(row.get(names["action"])) or ""
        ticker = clean(row.get(names["ticker"]))
        side = _actions.side(action)
        if side is None:
            label = action or "(no action)"
            skipped[label] = skipped.get(label, 0) + 1
            if ticker and _actions.is_corporate_action(action):
                corporate.append(CorporateAction(number, ticker, action))
            continue
        try:
            if ticker is None:
                raise ValueError("ticker is missing")
            order_id = clean(row.get(names["id"]))
            rows.append(
                TradeRow(
                    row_number=number,
                    trade_date=_trade_date(row.get(time_column)),
                    ticker=ticker,
                    side=side,
                    no_of_shares=positive(row.get(names["shares"]), names["shares"]),
                    price=positive(row.get(names["price"]), names["price"]),
                    currency=currency(row.get(names["currency"])),
                    fx_rate=_fx_rate(row.get(names["exchange_rate"])),
                    sdrt=_lenient(row.get(names["stamp_duty"])),
                    fx_fee=_lenient(row.get(names["conversion_fee"])),
                    dedup_key=f"t212:{order_id}" if order_id else _hash_key(row, columns),
                    isin=clean(row.get(names["isin"])),
                    name=clean(row.get(names["name"])),
                )
            )
        except ValueError as error:
            invalid.append(InvalidRow(number, ticker, str(error)))
    return ParseResult(rows, invalid, skipped, corporate)


def _hash_key(row: dict[str, str | None], columns: dict[str, Any]) -> str:
    """A key for a row with no ``ID``: the same trade in two files gets the same key."""
    from equicast.integrations._generic._trades import dedup_key
    from equicast.integrations._number import _to_decimal

    names = columns["names"]
    time = next((row[name] for name in columns["time"] if row.get(name)), None)
    return dedup_key(
        None,
        clean(time) or "",
        clean(row.get(names["ticker"])) or "",
        _actions.side(clean(row.get(names["action"])) or "") or "",
        float(_to_decimal(clean(row.get(names["shares"])) or "0")),
        float(_to_decimal(clean(row.get(names["price"])) or "0")),
    )
