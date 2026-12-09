"""Tests for the ticker request route."""

import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/market"


def test_the_ticker_request_without_a_type(client: TestClient) -> None:
    from urllib.parse import parse_qs, urlsplit

    url = client.get(f"{BASE}/ticker-request", params={"q": "newco"}).json()["url"]
    query = parse_qs(urlsplit(url).query)
    assert query["title"] == ["[Ticker] NEWCO: missing ticker"]
    assert "| Type | - |" in query["body"][0]


@pytest.mark.parametrize(
    "params", [{"q": ""}, {"q": "  "}, {}, {"q": "x" * 51}, {"q": "x", "type": "BOND"}]
)
def test_an_invalid_ticker_request_is_422(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(f"{BASE}/ticker-request", params=params).status_code == 422


def test_only_get_is_allowed_on_the_listing_routes(client: TestClient) -> None:
    assert client.post(f"{BASE}/screener").status_code == 405
    assert client.get(f"{BASE}/screener/refresh").status_code == 405
