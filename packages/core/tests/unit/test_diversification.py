from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any, cast

import pytest

from equicast import diversify
from equicast.errors import MarketDataError
from equicast.market import (
    AssetAllocation,
    FundHoldings,
    InstrumentDetails,
    SectorWeight,
    Snapshot,
)

if TYPE_CHECKING:
    from equicast.market import MarketSearch


class _Market:
    def __init__(
        self,
        kinds: dict[str, str],
        funds: dict[str, FundHoldings] | None = None,
        sectors: dict[str, str] | None = None,
        down: bool = False,
    ) -> None:
        self.kinds, self.funds, self.down = kinds, funds or {}, down
        self.sectors = sectors or {}

    def _check(self) -> None:
        if self.down:
            raise MarketDataError("down")

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        self._check()
        return [Snapshot(s, sector=self.sectors[s]) for s in symbols if s in self.sectors]

    def details(self, symbol: str) -> InstrumentDetails | None:
        self._check()
        kind = self.kinds.get(symbol)
        return InstrumentDetails(symbol=symbol, quote_type=kind) if kind else None

    def fund_holdings(self, symbol: str) -> FundHoldings | None:
        return self.funds.get(symbol)


def _fund(allocation: AssetAllocation, *sectors: tuple[str, float]) -> FundHoldings:
    return FundHoldings(
        sector_weights=tuple(SectorWeight(n, w) for n, w in sectors),
        asset_allocation=allocation,
    )


def _run(values: dict[str, float | None], market: _Market) -> Any:
    return diversify(values, cast("MarketSearch", market))


def _split(result: Any) -> tuple[dict[str, Any], dict[str, Any], dict[str, str]]:
    return (
        {s.name: pytest.approx(s.value) for s in result.sectors},
        {b.name: pytest.approx(b.value) for b in result.buckets},
        {u.symbol: u.reason for u in result.unclassified},
    )


def _reconciles(result: Any) -> None:
    parts = [*result.sectors, *result.buckets, *result.unclassified]
    assert sum(p.value or 0 for p in parts) == pytest.approx(result.total)


def test_stock() -> None:
    market = _Market({"AAPL": "EQUITY"}, sectors={"AAPL": "Technology"})
    result = _run({"AAPL": 100.0}, market)
    assert _split(result) == ({"Technology": 100}, {}, {})
    assert result.coverage.direct == pytest.approx(100)
    _reconciles(result)


@pytest.mark.parametrize(
    ("fund", "sectors", "buckets"),
    [
        (
            _fund(AssetAllocation(stocks=100), ("Technology", 60), ("Energy", 40)),
            {"Technology": 60, "Energy": 40},
            {},
        ),
        (_fund(AssetAllocation(bonds=98, cash=2)), {}, {"Fixed income": 98, "Cash": 2}),
        (
            _fund(AssetAllocation(stocks=60, bonds=30), ("Technology", 90)),
            {"Technology": 54},
            {"Fixed income": 30, "Other assets": 16},
        ),
    ],
    ids=["equity", "bond", "mixed"],
)
def test_fund(fund: FundHoldings, sectors: dict[str, float], buckets: dict[str, float]) -> None:
    result = _run({"F": 100.0}, _Market({"F": "ETF"}, {"F": fund}))
    assert _split(result) == (sectors, buckets, {})
    _reconciles(result)


def test_crypto() -> None:
    result = _run({"BTC-USD": 10.0}, _Market({"BTC-USD": "CRYPTOCURRENCY"}))
    assert _split(result) == ({}, {"Other assets": 10}, {})


@pytest.mark.parametrize(
    ("values", "market", "reason"),
    [
        ({"X": 10.0}, _Market({}), "no_data"),
        ({"X": 10.0}, _Market({"X": "ETF"}), "no_data"),
        ({"X": None}, _Market({"X": "EQUITY"}), "no_price"),
        ({"X": 10.0}, _Market({"X": "EQUITY"}, down=True), "unavailable"),
    ],
)
def test_unclassified(values: dict[str, float | None], market: _Market, reason: str) -> None:
    result = _run(values, market)
    assert _split(result) == ({}, {}, {"X": reason})
    _reconciles(result)


@pytest.mark.parametrize(("age", "stale"), [(1, False), (91, True)])
def test_fund_figures_are_dated_by_the_oldest(age: int, stale: bool) -> None:
    old = date.today() - timedelta(days=age)
    fund = _fund(AssetAllocation(stocks=100), ("Technology", 100))
    funds = {"NEW": replace(fund, as_of=date.today()), "OLD": replace(fund, as_of=old)}
    result = _run({"NEW": 1.0, "OLD": 1.0}, _Market({"NEW": "ETF", "OLD": "ETF"}, funds))
    assert (result.as_of, result.stale) == (old, stale)


def test_stocks_alone_have_no_fund_date() -> None:
    result = _run({"AAPL": 1.0}, _Market({"AAPL": "EQUITY"}, sectors={"AAPL": "Technology"}))
    assert (result.as_of, result.stale) == (None, False)
