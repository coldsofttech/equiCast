"""Plans the trades a file replays."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from equicast.integrations import AveragePriceRow, TradeRow

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from equicast.imports._ticker_mapping import ImportInstrument
    from equicast.imports._types import LedgerEntry, PlannedPosition, TradePlan
    from equicast.integrations import InvalidRow


def _plan_trades(
    rows: Iterable[TradeRow],
    held: Mapping[str, tuple[float, float]],
    ledger: Mapping[str, Sequence[LedgerEntry]],
    known: Iterable[tuple[str, str]],
    *,
    derive: bool,
) -> TradePlan:
    """Replay trades by date and work out the position each ticker ends with.

    ``held`` maps an upper-case ticker to the quantity and average price the account holds,
    ``ledger`` maps it to the trades already recorded, and ``known`` is the ``(ticker, dedup_key)``
    of every one. A trade already known, or repeated in the file, is a duplicate. A sell larger
    than the quantity held on its date is rejected and the rest carry on.

    With ``derive`` (a per-transaction account) the position is rebuilt from the ledger, so a
    holding with no entries yet counts as an opening balance and a trade dated before existing ones
    is replayed in order. Otherwise the replay starts from what the account holds.
    """
    from decimal import Decimal

    from equicast.imports._decimal import _dec
    from equicast.imports._positions_plan import cost_price
    from equicast.imports._types import (
        _EPSILON,
        _QUANTITY_DECIMALS,
        OPENING_DATE,
        LedgerEntry,
        PlannedPosition,
        TradePlan,
    )
    from equicast.integrations import InvalidRow

    seen = {(ticker.upper(), key) for ticker, key in known}
    by_ticker: dict[str, list[TradeRow]] = {}
    duplicates: list[TradeRow] = []
    for row in rows:
        mark = (row.ticker.upper(), row.dedup_key)
        if mark in seen:
            duplicates.append(row)
            continue
        seen.add(mark)
        by_ticker.setdefault(row.ticker.upper(), []).append(row)

    kept: list[TradeRow] = []
    rejected: list[InvalidRow] = []
    positions: list[PlannedPosition] = []
    openings: list[tuple[str, float, float]] = []
    for key, trades in by_ticker.items():
        quantity = average = Decimal(0)
        # (date, existing before new, order, side, shares, price, the new trade or None)
        events: list[tuple[str, int, int, str, float, float, TradeRow | None]] = []
        if derive:
            entries = list(ledger.get(key, ()))
            if not entries and held.get(key, (0.0, 0.0))[0] > 0:
                openings.append((key, *held[key]))
                entries = [LedgerEntry(OPENING_DATE, "BUY", *held[key])]
            events += [
                (e.trade_date, 0, i, e.side, e.quantity, e.price, None)
                for i, e in enumerate(entries)
            ]
        elif key in held:
            quantity, average = _dec(held[key][0]), _dec(held[key][1])
        events += [
            (t.trade_date, 1, t.row_number, t.side, t.no_of_shares, cost_price(t), t)
            for t in trades
        ]
        events.sort(key=lambda event: event[:3])

        net = bought = cost = Decimal(0)
        applied = 0
        for _, _, _, side, shares_f, price_f, trade in events:
            shares, price = _dec(shares_f), _dec(price_f)
            if side == "BUY":
                average = (quantity * average + shares * price) / (quantity + shares)
                quantity += shares
                if trade is not None:
                    net, bought, cost = net + shares, bought + shares, cost + shares * price
            elif trade is not None and shares - quantity > _EPSILON:
                rejected.append(
                    InvalidRow(
                        trade.row_number,
                        trade.ticker,
                        f"sells {trade.no_of_shares:g} but only {float(quantity):g} held on "
                        f"{trade.trade_date}",
                    )
                )
                continue
            else:
                quantity = max(quantity - shares, Decimal(0))
                if trade is not None:
                    net -= shares
            if trade is not None:
                kept.append(trade)
                applied += 1
        if applied:
            positions.append(
                PlannedPosition(
                    trades[0].ticker,
                    float(round(net, _QUANTITY_DECIMALS)),
                    float(cost / bought) if bought else 0.0,
                    float(round(quantity, _QUANTITY_DECIMALS)),
                    float(average),
                    key in held,
                    next((t.currency for t in reversed(trades) if t.currency), ""),
                )
            )
    kept.sort(key=lambda row: (row.trade_date, row.row_number))
    rejected.sort(key=lambda row: row.row_number)
    return TradePlan(kept, duplicates, rejected, positions, openings)


def _mapping_source(source: str) -> str:
    """Return the name saved mappings are filed under: a broker's own, or ``generic``."""
    return source if source == "trading212" else "generic"


def _key(ticker: str, isin: str | None) -> tuple[str, str]:
    return ticker.strip().upper(), (isin or "").strip().upper()


def _isin(row: AveragePriceRow | TradeRow) -> str | None:
    return row.isin if isinstance(row, TradeRow) else None


def _with_symbols(
    rows: Iterable[AveragePriceRow | TradeRow], instruments: Iterable[ImportInstrument]
) -> list[AveragePriceRow | TradeRow]:
    """Return the rows under their symbols; a row whose instrument has none is left out."""
    symbols = {_key(i.source_ticker, i.isin): i.symbol for i in instruments}
    mapped: list[AveragePriceRow | TradeRow] = []
    for row in rows:
        symbol = symbols.get(_key(row.ticker, _isin(row)))
        if not symbol:
            continue
        mapped.append(row if symbol.upper() == row.ticker.upper() else replace(row, ticker=symbol))
    return mapped


def _by_destination[Row: (AveragePriceRow, TradeRow)](
    rows: Iterable[Row], destinations: Mapping[str, int]
) -> dict[int, list[Row]]:
    """Group rows by the pie they go into (``0`` for the account), by their symbol."""
    groups: dict[int, list[Row]] = {}
    for row in rows:
        groups.setdefault(destinations.get(row.ticker.upper(), 0), []).append(row)
    return groups


def _positions(plans: Mapping[int, TradePlan]) -> list[PlannedPosition]:
    return [
        replace(position, pie_id=pie_id)
        for pie_id, plan in plans.items()
        for position in plan.positions
    ]
