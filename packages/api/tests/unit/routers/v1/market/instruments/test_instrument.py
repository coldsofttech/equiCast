"""Tests for the instrument details and profile routes."""

from typing import Any

from equicast.market import (
    CompanyProfile,
    InstrumentDetails,
    Officer,
)
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/market/instruments"


def test_details(client: TestClient, market: Any) -> None:
    market.results["details"] = InstrumentDetails(
        "AAPL", "Apple Inc.", "NMS", "EQUITY", "US0378331005", "US", "https://www.apple.com"
    )
    assert client.get(f"{BASE}/AAPL").json() == {
        "symbol": "AAPL",
        "name": "Apple Inc.",
        "exchange": "NMS",
        "quote_type": "EQUITY",
        "isin": "US0378331005",
        "tax_domicile": "US",
        "website": "https://www.apple.com",
        "icon_url": "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
    }


def test_details_without_a_website_have_no_icon_link(client: TestClient, market: Any) -> None:
    market.results["details"] = InstrumentDetails("AAPL")
    assert client.get(f"{BASE}/AAPL").json()["icon_url"] is None


def test_profile(client: TestClient, market: Any) -> None:
    market.results["profile"] = CompanyProfile(
        description="Phones.",
        sector="Technology",
        industry="Electronics",
        website="https://www.apple.com",
        address="One Apple Park Way",
        country="United States",
        region="us",
        employees=164000,
        first_trade_date="1980-12-12",
        ceos=(Officer("Tim Cook", "CEO"), Officer("Jane Roe", "Co-CEO")),
    )
    assert client.get(f"{BASE}/AAPL/profile").json() == {
        "description": "Phones.",
        "sector": "Technology",
        "industry": "Electronics",
        "website": "https://www.apple.com",
        "address": "One Apple Park Way",
        "country": "United States",
        "region": "us",
        "employees": 164000,
        "first_trade_date": "1980-12-12",
        "ceos": [{"name": "Tim Cook", "role": "CEO"}, {"name": "Jane Roe", "role": "Co-CEO"}],
    }


def test_an_empty_profile(client: TestClient, market: Any) -> None:
    market.results["profile"] = CompanyProfile()
    body = client.get(f"{BASE}/AAPL/profile").json()
    assert (body["employees"], body["ceos"]) == (None, [])


def test_several_instruments_in_one_call(client: TestClient, market: Any) -> None:
    market.results["details"] = InstrumentDetails("AAPL", "Apple Inc.")
    body = client.get(BASE, params={"symbols": "AAPL, AAPL"}).json()
    assert [item["symbol"] for item in body["instruments"]] == ["AAPL"]


def test_a_symbol_with_no_match_is_left_out(client: TestClient, market: Any) -> None:
    market.results["details"] = None
    assert client.get(BASE, params={"symbols": "NOPE"}).json() == {"instruments": []}


def test_too_many_symbols_are_refused(client: TestClient) -> None:
    symbols = ",".join(f"S{n}" for n in range(101))
    assert client.get(BASE, params={"symbols": symbols}).status_code == 422
