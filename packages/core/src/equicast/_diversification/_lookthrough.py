"""Classify each holding, spreading a fund's value over what the fund holds."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._diversification._models import Coverage, Diversification, Unclassified

if TYPE_CHECKING:
    from equicast.market import FundHoldings, MarketSearch, Snapshot

_FIXED_INCOME = "Fixed income"
_CASH = "Cash"
_OTHER_ASSETS = "Other assets"
_VIA_FUNDS = "Via funds"
_FUNDS = ("ETF", "MUTUALFUND")
_NON_EQUITY = {"CRYPTOCURRENCY": _OTHER_ASSETS, "FUTURE": _OTHER_ASSETS, "CURRENCY": _CASH}


class _Tally:
    """The running split of the holdings' value."""

    def __init__(self) -> None:
        self.parts: dict[str, float] = {}  # value of each sector slice, by a unique key
        self.classes: dict[str, tuple[str, str]] = {}  # that key's (sector, industry)
        self.buckets: dict[str, float] = {}
        self.unclassified: list[Unclassified] = []
        self.direct = 0.0
        self.funds = 0.0

    def sector(self, key: str, sector: str, industry: str, value: float) -> None:
        self.parts[key] = value
        self.classes[key] = (sector, industry)

    def bucket(self, name: str, value: float) -> None:
        if value > 0:
            self.buckets[name] = self.buckets.get(name, 0.0) + value

    def unknown(self, symbol: str, value: float | None, reason: str) -> None:
        self.unclassified.append(Unclassified(symbol, value, reason))


def _add_fund(tally: _Tally, symbol: str, value: float, fund: FundHoldings) -> None:
    allocation = fund.asset_allocation
    weights = fund.sector_weights
    split = (
        (allocation.stocks, allocation.bonds, allocation.cash, allocation.other)
        if allocation
        else (0.0, 0.0, 0.0, 0.0)
    )
    if not any(split):
        if not weights:
            tally.unknown(symbol, value, "no_data")
            return
        split = (100.0, 0.0, 0.0, 0.0)
    # Weights past 100% are scaled down so values still reconcile; a shortfall is other assets.
    whole = max(sum(split), 100.0)
    equity, bonds, cash, other = (value * part / whole for part in split)
    tally.bucket(_FIXED_INCOME, bonds)
    tally.bucket(_CASH, cash)
    tally.bucket(_OTHER_ASSETS, other + max(value - equity - bonds - cash - other, 0.0))
    if equity <= 0:
        return
    if not weights:
        tally.unknown(symbol, equity, "no_data")
        return
    spread = max(sum(w.weight for w in weights), 100.0)
    for weight in weights:
        part = equity * weight.weight / spread
        tally.sector(f"{symbol}|{weight.sector}", weight.sector, _VIA_FUNDS, part)
        tally.funds += part
    tally.bucket(_OTHER_ASSETS, equity * (spread - sum(w.weight for w in weights)) / spread)


def _add(
    tally: _Tally,
    symbol: str,
    value: float,
    market: MarketSearch,
    snapshots: dict[str, Snapshot] | None,
) -> None:
    from equicast.errors import MarketDataError

    try:
        details = market.details(symbol)
        kind = details.quote_type.upper() if details else ""
        if kind in _NON_EQUITY:
            tally.bucket(_NON_EQUITY[kind], value)
        elif kind in _FUNDS:
            fund = market.fund_holdings(symbol)
            if fund is None:
                tally.unknown(symbol, value, "no_data")
            else:
                _add_fund(tally, symbol, value, fund)
        elif kind == "EQUITY" and snapshots is None:
            tally.unknown(symbol, value, "unavailable")
        elif kind == "EQUITY" and (found := (snapshots or {}).get(symbol)) and found.sector:
            tally.sector(symbol, found.sector, found.industry, value)
            tally.direct += value
        else:
            tally.unknown(symbol, value, "no_data")
    except MarketDataError:
        tally.unknown(symbol, value, "unavailable")
    except ValueError:
        tally.unknown(symbol, value, "no_data")


def diversify(values: dict[str, float | None], market: MarketSearch) -> Diversification:
    """Split what each symbol is worth into sectors, looking through ETFs and mutual funds.

    A value of ``None`` means the holding has no known price. A symbol worth nothing is left out.
    Vendor failures never raise: the affected holdings are reported as unavailable.
    """
    from equicast._allocation import Weight, by_sector
    from equicast.errors import MarketDataError

    priced = {symbol: value for symbol, value in values.items() if value and value > 0}
    snapshots: dict[str, Snapshot] | None
    try:
        snapshots = {s.symbol.upper(): s for s in market.snapshots(list(priced))}
    except MarketDataError, ValueError:
        snapshots = None
    tally = _Tally()
    for symbol, value in values.items():
        if value is None:
            tally.unknown(symbol, None, "no_price")
        elif value > 0:
            _add(tally, symbol, value, market, snapshots)

    total = sum(priced.values())
    share = 100 / total if total > 0 else 0.0
    non_equity = sum(tally.buckets.values())
    unclassified = sum(u.value or 0.0 for u in tally.unclassified)
    return Diversification(
        total=total,
        sectors=by_sector(tally.parts, tally.classes),
        buckets=[
            Weight(name, tally.buckets[name], tally.buckets[name] * share)
            for name in (_FIXED_INCOME, _CASH, _OTHER_ASSETS)
            if name in tally.buckets
        ],
        unclassified=sorted(tally.unclassified, key=lambda u: (-(u.value or 0.0), u.symbol)),
        coverage=Coverage(
            direct=tally.direct * share,
            funds=tally.funds * share,
            non_equity=non_equity * share,
            unclassified=unclassified * share,
        ),
    )
