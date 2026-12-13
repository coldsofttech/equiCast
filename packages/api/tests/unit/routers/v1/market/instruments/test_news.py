"""Tests for the news route."""

from datetime import UTC, datetime
from typing import Any

import pytest
from equicast.market import (
    NewsArticle,
)
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/market/instruments"


def article(**fields: Any) -> NewsArticle:
    base: dict[str, Any] = {
        "title": "Apple rises",
        "publisher": "Example",
        "url": "https://news.example/a",
        "published": datetime(2026, 3, 2, 14, tzinfo=UTC),
        "summary": "A summary",
        "image": "https://img.example/a.jpg",
    }
    base.update(fields)
    return NewsArticle(**base)


def test_news(client: TestClient, market: Any) -> None:
    market.results["news"] = [article()]
    [item] = client.get(f"{BASE}/AAPL/news").json()["articles"]
    assert item["title"] == "Apple rises"
    assert item["publisher"] == "Example"
    assert item["url"] == "https://news.example/a"
    assert item["published"].startswith("2026-03-02T14:00:00")
    assert (item["summary"], item["image"]) == ("A summary", "https://img.example/a.jpg")


def test_the_days_are_passed_on(client: TestClient, market: Any) -> None:
    client.get(f"{BASE}/AAPL/news", params={"days": 7})
    client.get(f"{BASE}/AAPL/news")
    assert market.called("news") == [("AAPL", 7), ("AAPL", 30)]


def test_a_long_summary_is_cut_to_two_thousand_characters(client: TestClient, market: Any) -> None:
    market.results["news"] = [article(summary="s" * 5000)]
    [item] = client.get(f"{BASE}/AAPL/news").json()["articles"]
    assert len(item["summary"]) == 2000


def test_news_keeps_the_markets_order(client: TestClient, market: Any) -> None:
    market.results["news"] = [article(title="newest"), article(title="older")]
    titles = [a["title"] for a in client.get(f"{BASE}/AAPL/news").json()["articles"]]
    assert titles == ["newest", "older"]


@pytest.mark.parametrize("days", [0, -1, 366])
def test_days_out_of_range_are_422(client: TestClient, market: Any, days: int) -> None:
    assert client.get(f"{BASE}/AAPL/news", params={"days": days}).status_code == 422
    assert market.calls == []
