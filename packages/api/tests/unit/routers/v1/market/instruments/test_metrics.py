"""Tests for the key figure, growth and pressure routes."""

from typing import Any

import pytest
from equicast.models import InstrumentStats, PriceRange
from fastapi.testclient import TestClient

from equicast_api import _market_sync

BASE = "/api/v1/users/me/market/instruments"


def test_growth_is_keyed_by_years_as_text(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_market_sync, "stored_cagr", lambda _: {1: 0.1, 5: None, 10: 0.07})
    assert client.get(f"{BASE}/AAPL/cagr").json() == {
        "cagr": {"1": 0.1, "5": None, "10": 0.07},
        "pending": False,
    }


def test_growth_is_pending_until_the_history_is_stored(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_market_sync, "stored_cagr", lambda _: None)
    assert client.get(f"{BASE}/AAPL/cagr").json() == {"cagr": {}, "pending": True}


def test_stats_copy_every_figure(client: TestClient, market: Any) -> None:
    market.results["stats"] = InstrumentStats(
        currency="USD",
        price=100.0,
        market_cap=1e9,
        pe_ratio=25.0,
        beta=1.2,
        volatility=0.2,
        dividend_yield=0.01,
        dividend_rate=1.0,
        dividend_frequency="Quarterly",
        payout_ratio=0.3,
        forward_pe=20.0,
        peg_ratio=2.0,
        price_to_book=3.0,
        price_to_sales=4.0,
        ev_to_ebitda=12.0,
        trailing_eps=4.0,
        forward_eps=5.0,
        free_cash_flow_per_share=7.0,
        gross_margin=0.4,
        operating_margin=0.3,
        profit_margin=0.2,
        return_on_equity=0.5,
        return_on_assets=0.1,
        debt_to_equity=1.5,
        sharpe_ratio=1.1,
        max_drawdown=-0.3,
        day=PriceRange(98.0, 102.0),
        year=PriceRange(80.0, 120.0),
    )
    body = client.get(f"{BASE}/AAPL/stats").json()
    assert body["currency"] == "USD"
    assert body["dividend_frequency"] == "Quarterly"
    assert body["day"] == {"low": 98.0, "high": 102.0}
    assert body["year"] == {"low": 80.0, "high": 120.0}
    expected = InstrumentStats.__dataclass_fields__
    assert set(body) == {*expected, "risk"}
    assert body["risk"] is None  # no details, so nothing to rate
    for name in expected:
        if name not in {"day", "year"}:
            assert body[name] == getattr(market.results["stats"], name), name


def test_stats_with_nothing_but_a_currency(client: TestClient, market: Any) -> None:
    market.results["stats"] = InstrumentStats(currency="GBP")
    body = client.get(f"{BASE}/AAPL/stats").json()
    assert body["currency"] == "GBP"
    assert body["price"] is None
    assert (body["day"], body["year"]) == (None, None)


def test_pressure(client: TestClient, market: Any) -> None:
    market.results["pressure"] = (0.6, 0.4)
    assert client.get(f"{BASE}/AAPL/pressure").json() == {"buyers": 0.6, "sellers": 0.4}


def test_no_pressure_without_enough_history(client: TestClient) -> None:
    assert client.get(f"{BASE}/AAPL/pressure").json() == {"buyers": None, "sellers": None}
