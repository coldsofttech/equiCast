"""The allocation endpoints read the market database only and say when data is missing."""

from types import SimpleNamespace

import pytest
from equicast.errors import MarketDataError
from equicast.market import FundHoldings

from equicast_api import _market_sync
from equicast_api._routers._v1._users._accounts._allocation_groups import (
    _asset_groups,
    _cap_groups,
)
from equicast_api._stored_market import StoredMarket


@pytest.fixture
def stored(monkeypatch: pytest.MonkeyPatch) -> None:
    kinds = {"AAPL": ("EQUITY", "Apple"), "VOO": ("ETF", "Vanguard"), "NEW": ("EQUITY", "New")}
    monkeypatch.setattr(
        _market_sync, "stored_instruments", lambda s: {k: kinds[k] for k in s if k in kinds}
    )
    monkeypatch.setattr(
        _market_sync,
        "stored_profiles",
        lambda s: {k: ("Tech", "Hardware") for k in s if k == "AAPL"},
    )
    monkeypatch.setattr(
        _market_sync, "stored_fund_holdings", lambda s: {k: FundHoldings() for k in s if k == "VOO"}
    )


def test_stored_data_answers_without_pending(stored: None) -> None:
    market = StoredMarket(["aapl", "VOO"])
    assert not market.pending
    details = market.details("AAPL")
    assert details is not None
    assert details.quote_type == "EQUITY"
    assert market.snapshots(["AAPL"])[0].sector == "Tech"
    assert market.fund_holdings("voo") is not None


def test_a_symbol_without_a_stored_profile_is_pending(stored: None) -> None:
    market = StoredMarket(["AAPL", "NEW"])
    assert market.pending
    assert [s.symbol for s in market.snapshots(["AAPL", "NEW"])] == ["AAPL"]


def test_an_unknown_symbol_is_pending_and_has_no_details(stored: None) -> None:
    market = StoredMarket(["ZZZ"])
    assert market.pending
    assert market.details("ZZZ") is None


def test_fund_holdings_not_stored_yet_raise(monkeypatch: pytest.MonkeyPatch, stored: None) -> None:
    monkeypatch.setattr(_market_sync, "stored_fund_holdings", lambda s: {})
    market = StoredMarket(["VOO"])
    assert market.pending
    with pytest.raises(MarketDataError):
        market.fund_holdings("VOO")


def test_asset_groups_flag_missing_kinds(stored: None) -> None:
    groups, pending = _asset_groups(["AAPL", "ZZZ"])
    assert groups["AAPL"] == "Stocks"
    assert pending


def test_cap_groups_convert_to_dollars_and_flag_missing(monkeypatch: pytest.MonkeyPatch) -> None:

    def quote(price: float, currency: str = "") -> tuple[SimpleNamespace, str]:
        return SimpleNamespace(price=price, currency=currency), ""

    stored = {"AAPL": quote(1.0, "USD"), "BP.L": quote(1.0, "GBP"), "GBPUSD=X": quote(2.0)}
    monkeypatch.setattr(
        _market_sync, "stored_quotes", lambda s: {k: stored[k] for k in s if k in stored}
    )
    monkeypatch.setattr(_market_sync, "stored_market_caps", lambda s: {"AAPL": 3e12, "BP.L": 1e9})
    groups, pending = _cap_groups(["AAPL", "BP.L", "NEW"], "GBP")
    assert groups["AAPL"] != groups["BP.L"]
    assert groups["NEW"] == "Unknown"
    assert pending
