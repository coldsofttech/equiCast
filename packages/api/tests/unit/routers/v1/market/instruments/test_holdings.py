"""Tests for the fund holdings route."""

from typing import Any

import pytest
from equicast.errors import MarketDataError
from equicast.market import AssetAllocation, FundHolding, FundHoldings, SectorWeight
from fastapi.testclient import TestClient

URL = "/api/v1/users/me/market/instruments/VOO/holdings"


def test_holdings(client: TestClient, market: Any) -> None:
    market.results["fund_holdings"] = FundHoldings(
        top_holdings=(FundHolding("AAPL", "Apple Inc", 7.7),),
        sector_weights=(SectorWeight("Technology", 38.3),),
        asset_allocation=AssetAllocation(stocks=99.9, cash=0.1),
    )
    assert client.get(URL).json() == {
        "top_holdings": [{"symbol": "AAPL", "name": "Apple Inc", "weight": 7.7}],
        "sector_weights": [{"sector": "Technology", "weight": 38.3}],
        "asset_allocation": {"stocks": 99.9, "bonds": 0.0, "cash": 0.1, "other": 0.0},
        "as_of": None,
    }
    assert market.called("fund_holdings") == [("VOO",)]


def test_no_data_is_an_empty_answer(client: TestClient, market: Any) -> None:
    assert client.get(URL).json() == {
        "top_holdings": [],
        "sector_weights": [],
        "asset_allocation": None,
        "as_of": None,
    }


@pytest.mark.parametrize(
    ("error", "code"), [(MarketDataError("down"), 502), (ValueError("bad"), 422)]
)
def test_errors(client: TestClient, market: Any, error: Exception, code: int) -> None:
    market.results["fund_holdings"] = error
    assert client.get(URL).status_code == code
