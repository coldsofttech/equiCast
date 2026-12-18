"""Tests for the market status and price routes."""

from datetime import UTC, date, datetime
from typing import Any

import pytest
from equicast.market import (
    IntradayBar,
    IntradaySeries,
    PriceBar,
    Quote,
)
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/market/instruments"


DAY = date(2026, 3, 2)


@pytest.mark.parametrize("state", [True, False, None])
def test_market_status(client: TestClient, market: Any, state: bool | None) -> None:
    market.results["market_open"] = state
    assert client.get(f"{BASE}/AAPL/market-status").json() == {"open": state}


def test_a_first_live_request_has_no_price_yet(
    client: TestClient, live: Any, equicast: Any
) -> None:
    body = client.get(f"{BASE}/AAPL/live").json()
    assert body == {
        "price": None,
        "previous_close": None,
        "change_percent": None,
        "currency": "",
        "updated": None,
    }
    assert live.calls == [(f"{equicast.guids()[0]}|yahoo_finance", "AAPL", 5)]


def test_a_stored_live_price_is_returned_with_its_change(
    client: TestClient, live: Any, equicast: Any
) -> None:
    live.answer = (Quote(110.0, 100.0, "USD"), datetime(2026, 3, 2, 12, tzinfo=UTC))
    body = client.get(f"{BASE}/AAPL/live").json()
    assert body["price"] == 110.0
    assert body["previous_close"] == 100.0
    assert body["change_percent"] == pytest.approx(0.1)
    assert body["currency"] == "USD"
    assert body["updated"].startswith("2026-03-02T12:00:00")


def test_a_price_in_the_market_database_is_returned_without_the_live_refresher(
    client: TestClient, live: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast_api import _market_sync

    stored = {"AAPL": (Quote(110.0, 100.0, "USD"), "2026-03-02T12:00:00+00:00")}
    monkeypatch.setattr(_market_sync, "stored_quotes", lambda symbols: stored)
    body = client.get(f"{BASE}/aapl/live").json()
    assert (body["price"], body["currency"]) == (110.0, "USD")
    assert body["change_percent"] == pytest.approx(0.1)
    assert body["updated"].startswith("2026-03-02T12:00:00")
    assert live.calls == []


@pytest.mark.parametrize("previous", [None, 0.0])
def test_no_change_without_a_previous_close(
    client: TestClient, live: Any, previous: float | None
) -> None:
    live.answer = (Quote(110.0, previous, "USD"), datetime(2026, 3, 2, tzinfo=UTC))
    assert client.get(f"{BASE}/AAPL/live").json()["change_percent"] is None


def test_the_refresh_rate_and_provider_are_passed_on(
    client: TestClient, live: Any, equicast: Any
) -> None:
    client.get(
        f"{BASE}/AAPL/live",
        params={"refresh_minutes": 15},
        headers={"X-Market-Provider": "yahoo_finance"},
    )
    assert live.calls == [(f"{equicast.guids()[0]}|yahoo_finance", "AAPL", 15)]


@pytest.mark.parametrize("minutes", [0, -1, 61])
def test_a_refresh_rate_out_of_range_is_422(client: TestClient, live: Any, minutes: int) -> None:
    assert client.get(f"{BASE}/AAPL/live", params={"refresh_minutes": minutes}).status_code == 422
    assert live.calls == []


def test_a_blank_symbol_is_422(client: TestClient, live: Any, equicast: Any) -> None:
    assert client.get(f"{BASE}/%20/live").status_code == 422
    assert live.calls == []


def test_an_unknown_provider_is_422(client: TestClient) -> None:
    assert (
        client.get(f"{BASE}/AAPL/live", headers={"X-Market-Provider": "bloomberg"}).status_code
        == 422
    )


def test_history_is_returned_as_parallel_lists(client: TestClient, market: Any) -> None:
    market.results["history"] = [
        PriceBar(DAY, 1.0, 3.0, 0.5, 2.0, 100),
        PriceBar(date(2026, 3, 3), 2.0, 4.0, 1.5, 3.0, 200),
    ]
    assert client.get(f"{BASE}/AAPL/history").json() == {
        "dates": ["2026-03-02", "2026-03-03"],
        "open": [1.0, 2.0],
        "high": [3.0, 4.0],
        "low": [0.5, 1.5],
        "close": [2.0, 3.0],
    }


def test_no_history_is_empty_lists(client: TestClient) -> None:
    assert client.get(f"{BASE}/AAPL/history").json() == {
        "dates": [],
        "open": [],
        "high": [],
        "low": [],
        "close": [],
    }


def test_intraday_with_a_session(client: TestClient, market: Any) -> None:
    start = datetime(2026, 3, 2, 14, 30, tzinfo=UTC)
    end = datetime(2026, 3, 2, 21, tzinfo=UTC)
    bar = IntradayBar(datetime(2026, 3, 2, 15, tzinfo=UTC), 1.0, 2.0, 0.5, 1.5, 10)
    market.results["intraday"] = IntradaySeries([bar], start, end)
    body = client.get(f"{BASE}/AAPL/intraday").json()
    assert body["times"] == ["2026-03-02T15:00:00+00:00"]
    assert (body["open"], body["high"], body["low"], body["close"]) == ([1.0], [2.0], [0.5], [1.5])
    assert body["session_start"].startswith("2026-03-02T14:30:00")
    assert body["session_end"].startswith("2026-03-02T21:00:00")


def test_intraday_without_a_session(client: TestClient, market: Any) -> None:
    market.results["intraday"] = IntradaySeries()
    body = client.get(f"{BASE}/AAPL/intraday").json()
    assert body["times"] == []
    assert (body["session_start"], body["session_end"]) == (None, None)


@pytest.mark.parametrize(
    ("params", "interval"), [({}, "1h"), ({"interval": "5m"}, "5m"), ({"interval": "1h"}, "1h")]
)
def test_the_interval_is_passed_on(
    client: TestClient, market: Any, params: dict[str, str], interval: str
) -> None:
    market.results["intraday"] = IntradaySeries()
    client.get(f"{BASE}/AAPL/intraday", params=params)
    assert market.called("intraday") == [("AAPL", interval)]


@pytest.mark.parametrize("interval", ["1d", "15m", "", "1H"])
def test_an_unsupported_interval_is_422(client: TestClient, market: Any, interval: str) -> None:
    assert client.get(f"{BASE}/AAPL/intraday", params={"interval": interval}).status_code == 422
    assert market.calls == []


def test_stored_intraday_bars_are_returned_without_asking_the_vendor(
    client: TestClient, market: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast_api import _market_sync

    start = datetime(2026, 3, 2, 14, 30, tzinfo=UTC)
    bar = IntradayBar(datetime(2026, 3, 2, 15, tzinfo=UTC), 1.0, 2.0, 0.5, 1.5, 10)
    monkeypatch.setattr(
        _market_sync, "stored_intraday", lambda symbol, interval="1h": IntradaySeries([bar], start)
    )
    body = client.get(f"{BASE}/AAPL/intraday", params={"interval": "5m"}).json()
    assert body["close"] == [1.5]
    assert body["session_start"].startswith("2026-03-02T14:30:00")
    assert market.called("intraday") == []
