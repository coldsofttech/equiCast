"""Plans the positions an average-price file sets."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from equicast_integrations import AveragePriceRow, TradeRow

    from equicast._imports._types import PlannedPosition


def split_currency(code: str) -> tuple[str, int]:
    """Return a currency's major code and how many of it make one unit (100 for ``GBp``)."""
    from equicast._imports._types import _MINOR_CURRENCIES

    major, divisor = _MINOR_CURRENCIES.get(code, (code, 1))
    return major.upper(), divisor


def cost_price(trade: TradeRow) -> float:
    """Return what a share of a trade cost, in the default currency.

    A price in a minor currency (pence, ``GBp``) is turned into the major one, then multiplied by
    the row's ``fx_rate`` (a row without one is taken as already in the default currency). A buy
    also carries its ``sdrt`` and ``fx_fee``, spread over its shares; a sell's fees do not change
    the average.
    """
    from decimal import Decimal

    price = Decimal(trade.price)
    price /= split_currency(trade.currency or "")[1]
    if trade.fx_rate:
        price *= Decimal(trade.fx_rate)
    if trade.side == "BUY":
        fees = Decimal(trade.sdrt or 0) + Decimal(trade.fx_fee or 0)
        price += fees / Decimal(trade.no_of_shares)
    return float(price)


def _detect_source(content: bytes) -> str:
    """Return the name of the reader that fits the file's header."""
    from equicast_integrations import detect_provider

    return detect_provider(content)


def _combine(
    quantity: float, average_price: float, add_quantity: float, add_price: float
) -> tuple[float, float]:
    from equicast._imports._types import _QUANTITY_DECIMALS

    total = quantity + add_quantity
    average = (quantity * average_price + add_quantity * add_price) / total
    return round(total, _QUANTITY_DECIMALS), average


def _plan_average_positions(
    rows: Iterable[AveragePriceRow],
    held: Mapping[str, tuple[float, float]],
    rates: Mapping[str, float] | None = None,
) -> list[PlannedPosition]:
    """Work out the position each ticker ends with.

    Rows for one ticker are combined at a weighted average, then added to what the account holds
    (``held`` maps an upper-case ticker to its quantity and average price). The result is in the
    order each ticker first appears.

    ``rates`` maps a currency, as a row spells it, to the rate from its major currency to the
    default one; a price in that currency is converted (a minor currency such as ``GBp`` is first
    turned into its major one) and a row in another currency is taken as already converted.
    """
    from decimal import Decimal

    from equicast._imports._types import _QUANTITY_DECIMALS, PlannedPosition

    combined: dict[str, tuple[str, float, float]] = {}
    originals: dict[str, float] = {}
    currencies: dict[str, str] = {}
    applied: dict[str, float] = {}
    for row in rows:
        key = row.ticker.upper()
        currencies[key] = row.currency or currencies.get(key, "")
        fx_rate = (rates or {}).get(row.currency or "")
        applied[key] = fx_rate or applied.get(key, 1.0)
        price = row.average_price
        if fx_rate:
            price = float(Decimal(price) / split_currency(row.currency or "")[1] * Decimal(fx_rate))
        if key in combined:
            ticker, quantity, total = combined[key]
            before = quantity
            quantity, total = _combine(quantity, total, row.no_of_shares, price)
            originals[key] = _combine(before, originals[key], row.no_of_shares, row.average_price)[
                1
            ]
            combined[key] = (ticker, quantity, total)
        else:
            combined[key] = (row.ticker, row.no_of_shares, price)
            originals[key] = row.average_price

    planned: list[PlannedPosition] = []
    for key, (ticker, add_quantity, add_price) in combined.items():
        existing = key in held and held[key][0] > 0
        if existing:
            quantity, average = _combine(*held[key], add_quantity, add_price)
        else:
            quantity, average = round(add_quantity, _QUANTITY_DECIMALS), add_price
        planned.append(
            PlannedPosition(
                ticker,
                add_quantity,
                add_price,
                quantity,
                average,
                key in held,
                currencies[key],
                fx_rate=applied[key],
                original_price=originals[key],
            )
        )
    return planned
