"""The store keeps what allocation needs, and the sync reads it back without the vendor."""

from datetime import date
from pathlib import Path

import pytest

from equicast.market import AssetAllocation, FundHolding, FundHoldings, SectorWeight
from equicast.market._db import _MarketDatabase
from equicast.market._models import CompanyProfile, InstrumentDetails
from equicast.market._store import _MarketStore


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    return _MarketStore(_MarketDatabase(tmp_path / "market.db"))


def test_fund_holdings_round_trip(store: _MarketStore) -> None:
    held = FundHoldings(
        top_holdings=(FundHolding("AAPL", "Apple", 7.0),),
        sector_weights=(SectorWeight("Technology", 30.0),),
        asset_allocation=AssetAllocation(stocks=99.0, cash=1.0),
        as_of=date(2026, 9, 30),
    )
    store._save_fund_holdings("VOO", held)
    store._save_fund_holdings("NOFUND", None)
    found = store._fund_holdings(["VOO", "NOFUND", "MISSING"])
    assert found == {"VOO": held, "NOFUND": None}


def test_market_cap_comes_from_the_instrument(store: _MarketStore) -> None:
    from equicast.market._sync._datasets import _info_of

    instruments = _info_of(store)._instruments
    instruments._put("AAPL", InstrumentDetails("AAPL", quote_type="EQUITY", market_cap=3e12))
    instruments._put("VOO", InstrumentDetails("VOO", quote_type="ETF", market_cap=5e11))
    instruments._put("EMPTY", InstrumentDetails("EMPTY", quote_type="EQUITY"))
    caps = store._market_caps(["AAPL", "VOO", "EMPTY", "NEW"])
    assert caps == {"AAPL": 3e12, "VOO": 5e11, "EMPTY": None}


def test_profiles_are_read_in_batch(store: _MarketStore) -> None:
    from equicast.market._sync._datasets import _info_of

    _info_of(store)._profiles._put("AAPL", CompanyProfile(sector="Tech", industry="Hardware"))
    _info_of(store)._instruments._put("AAPL", InstrumentDetails("AAPL", quote_type="EQUITY"))
    assert store._profiles(["AAPL", "NEW"]) == {"AAPL": ("Tech", "Hardware")}
