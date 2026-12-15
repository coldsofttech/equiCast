"""Tests for flagging holdings the market has no usable data for."""

from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from equicast.market import PriceBar
from fastapi.testclient import TestClient


@pytest.fixture
def holdings_url(client: TestClient, make_user) -> str:  # type: ignore[no-untyped-def]
    make_user()
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    return f"/api/v1/users/me/accounts/{account['id']}/holdings"


def _add(client: TestClient, url: str, ticker: str) -> None:
    body = {"ticker": ticker, "quantity": 1, "average_price": 10}
    assert client.post(url, json=body).status_code == 201


def _bar(days_ago: int) -> PriceBar:
    return PriceBar(date.today() - timedelta(days=days_ago), 1, 1, 1, 1, 1)


def test_a_ticker_with_no_history_is_flagged_and_valued_at_cost(
    client: TestClient, holdings_url: str
) -> None:
    _add(client, holdings_url, "RNO.L")
    item = client.get(holdings_url).json()[0]
    assert item["delisted"] is True
    assert item["price"] is None
    assert item["value"] == 10


def test_a_ticker_whose_last_bar_is_old_is_flagged(
    client: TestClient, holdings_url: str, market: Any
) -> None:
    market.results["quote"] = SimpleNamespace(price=209.7, currency="")
    market.results["history"] = [_bar(130)]
    _add(client, holdings_url, "EA")
    assert client.get(holdings_url).json()[0]["delisted"] is True


def test_a_live_ticker_is_not_flagged(client: TestClient, holdings_url: str, market: Any) -> None:
    market.results["quote"] = SimpleNamespace(price=7.0, currency="")
    market.results["history"] = [_bar(1)]
    _add(client, holdings_url, "AAPL")
    assert client.get(holdings_url).json()[0]["delisted"] is False


def test_a_ticker_checked_today_is_not_checked_again(
    client: TestClient, holdings_url: str, market: Any
) -> None:
    market.results["quote"] = SimpleNamespace(price=7.0, currency="")
    market.results["history"] = [_bar(1)]
    _add(client, holdings_url, "AAPL")
    client.get(holdings_url)
    client.get(holdings_url)
    assert len(market.called("history")) == 1
