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


class _Market:
    def __init__(self, kinds, funds=None, sectors=None, down=False):
        self.kinds, self.funds, self.down = kinds, funds or {}, down
        self.sectors = sectors or {}

    def _check(self):
        if self.down:
            raise MarketDataError("down")

    def snapshots(self, symbols):
        self._check()
        return [Snapshot(s, sector=self.sectors[s]) for s in symbols if s in self.sectors]

    def details(self, symbol):
        self._check()
        kind = self.kinds.get(symbol)
        return InstrumentDetails(symbol=symbol, quote_type=kind) if kind else None

    def fund_holdings(self, symbol):
        return self.funds.get(symbol)


def _fund(allocation, *sectors):
    return FundHoldings(
        sector_weights=tuple(SectorWeight(n, w) for n, w in sectors),
        asset_allocation=allocation,
    )


def _split(result):
    return (
        {s.name: pytest.approx(s.value) for s in result.sectors},
        {b.name: pytest.approx(b.value) for b in result.buckets},
        {u.symbol: u.reason for u in result.unclassified},
    )


def _reconciles(result):
    parts = [*result.sectors, *result.buckets, *result.unclassified]
    assert sum(p.value or 0 for p in parts) == pytest.approx(result.total)


def test_stock():
    market = _Market({"AAPL": "EQUITY"}, sectors={"AAPL": "Technology"})
    result = diversify({"AAPL": 100.0}, market)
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
def test_fund(fund, sectors, buckets):
    result = diversify({"F": 100.0}, _Market({"F": "ETF"}, {"F": fund}))
    assert _split(result) == (sectors, buckets, {})
    _reconciles(result)


def test_crypto():
    result = diversify({"BTC-USD": 10.0}, _Market({"BTC-USD": "CRYPTOCURRENCY"}))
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
def test_unclassified(values, market, reason):
    result = diversify(values, market)
    assert _split(result) == ({}, {}, {"X": reason})
    _reconciles(result)
