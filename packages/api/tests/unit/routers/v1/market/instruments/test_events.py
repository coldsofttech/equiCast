"""Tests for the dividend and event routes."""

from datetime import date
from typing import Any

import pytest
from equicast.market import (
    EarningsEvent,
    RatingEvent,
    SplitEvent,
)
from equicast.models import DividendPayment
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/market/instruments"


DAY = date(2026, 3, 2)


def test_dividends(client: TestClient, market: Any) -> None:
    market.results["dividends"] = [
        DividendPayment(DAY, 0.25, "USD", 0.19, 0.76),
        DividendPayment(date(2026, 6, 1), 0.3, None),
    ]
    assert client.get(f"{BASE}/AAPL/dividends").json() == {
        "payments": [
            {
                "date": "2026-03-02",
                "amount": 0.25,
                "currency": "USD",
                "converted": 0.19,
                "rate": 0.76,
            },
            {
                "date": "2026-06-01",
                "amount": 0.3,
                "currency": None,
                "converted": None,
                "rate": None,
            },
        ]
    }


def test_the_currency_defaults_to_pounds(client: TestClient, market: Any) -> None:
    client.get(f"{BASE}/AAPL/dividends")
    client.get(f"{BASE}/AAPL/dividends", params={"currency": "USD"})
    assert market.called("dividends") == [("AAPL", "GBP"), ("AAPL", "USD")]


@pytest.mark.parametrize("currency", ["", "US", "USDD"])
def test_a_currency_of_the_wrong_length_is_422(
    client: TestClient, market: Any, currency: str
) -> None:
    assert client.get(f"{BASE}/AAPL/dividends", params={"currency": currency}).status_code == 422
    assert market.calls == []


def test_events_of_every_kind(client: TestClient, market: Any) -> None:
    market.results["events"] = [
        SplitEvent(date(2020, 8, 31), 4.0),
        RatingEvent(date(2026, 2, 1), "Acme", "up", "Hold", "Buy", "Raises", 100.0, 120.0),
        EarningsEvent(DAY, 1.5, 1.6, 6.7),
    ]
    events = client.get(f"{BASE}/AAPL/events").json()["events"]
    assert [e["type"] for e in events] == ["split", "rating", "earnings"]
    assert events[0] == {"type": "split", "date": "2020-08-31", "ratio": 4.0}
    assert events[1] == {
        "type": "rating",
        "date": "2026-02-01",
        "firm": "Acme",
        "action": "up",
        "from_grade": "Hold",
        "to_grade": "Buy",
        "price_target_action": "Raises",
        "prior_price_target": 100.0,
        "current_price_target": 120.0,
    }
    assert events[2] == {
        "type": "earnings",
        "date": "2026-03-02",
        "eps_estimate": 1.5,
        "reported_eps": 1.6,
        "surprise_pct": 6.7,
    }


def test_an_earnings_date_not_yet_reported(client: TestClient, market: Any) -> None:
    market.results["events"] = [EarningsEvent(DAY)]
    [event] = client.get(f"{BASE}/AAPL/events").json()["events"]
    assert (event["eps_estimate"], event["reported_eps"], event["surprise_pct"]) == (
        None,
        None,
        None,
    )


def test_no_events_is_an_empty_list(client: TestClient) -> None:
    assert client.get(f"{BASE}/AAPL/events").json() == {"events": []}
