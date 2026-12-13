"""Looking up an ISIN."""

from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl, urlparse

import pytest
from equicast.errors import MarketDataError
from equicast.market import InstrumentDetails

from equicast_api._routers._v1._users import _isin as module

if TYPE_CHECKING:
    from types import SimpleNamespace

    from fastapi.testclient import TestClient


VWRL = "IE00B3RBWM25"


APPLE = "US0378331005"


def url(symbol: str = "VWRL", user_id: int = 1) -> str:
    return f"/api/v1/users/me/isin/{symbol}"


def issue(report_url: str) -> dict[str, str]:
    return dict(parse_qsl(urlparse(report_url).query))


def test_the_dependency_builds_one_store_per_database(tmp_path: Path) -> None:
    module._isin_store_at.cache_clear()
    path = tmp_path / "one.db"
    assert module._isin_store_at(path) is module._isin_store_at(path)
    module._isin_store_at.cache_clear()


def test_the_users_own_isin_wins(client: TestClient, stores: SimpleNamespace, market: Any) -> None:
    stores.isins.set_override(1, "VWRL", "LSE", VWRL)
    body = client.get(url(), params={"exchange": "LSE"}).json()
    assert body == {"isin": VWRL, "source": "user", "report_url": None}
    assert market.called("details") == []


def test_the_community_isin_is_next(
    client: TestClient, stores: SimpleNamespace, market: Any
) -> None:
    stores.isin_list._items = {"VWRL|LSE": VWRL}
    body = client.get(url(), params={"exchange": "lse"}).json()
    assert (body["isin"], body["source"]) == (VWRL, "community")
    assert market.called("details") == []


def test_the_vendors_isin_comes_last(client: TestClient, market: Any) -> None:
    market.results["details"] = InstrumentDetails("AAPL", isin=APPLE)
    body = client.get(url("AAPL"), params={"exchange": "NMS"}).json()
    assert (body["isin"], body["source"], body["report_url"]) == (APPLE, "provider", None)
    assert market.called("details") == [("AAPL",)]


def test_a_vendor_failure_leaves_the_isin_unknown(client: TestClient, market: Any) -> None:
    market.results["details"] = MarketDataError("offline")
    body = client.get(url("AAPL")).json()
    assert (body["isin"], body["source"]) == (None, None)
    assert body["report_url"].startswith("https://github.com/")


def test_a_missing_isin_comes_with_a_prefilled_report(client: TestClient, market: Any) -> None:
    body = client.get(
        url("VWRL"),
        params={"exchange": "LSE", "name": "Vanguard FTSE", "instrument_type": "ETF"},
    ).json()
    assert body["isin"] is None
    fields = issue(body["report_url"])
    assert fields["title"] == "[ISIN] VWRL.LSE: missing ISIN"
    assert fields["labels"] == "isin-missing"
    assert "| Name | Vanguard FTSE |" in fields["body"]
    assert "| Instrument type | ETF |" in fields["body"]


def test_the_report_names_the_market_provider_from_the_header(client: TestClient) -> None:
    body = client.get(url(), headers={"X-Market-Provider": "yahoo_finance"}).json()
    assert "| Market provider | yahoo_finance |" in issue(body["report_url"])["body"]


def test_an_unknown_market_provider_is_422(client: TestClient) -> None:
    assert client.get(url(), headers={"X-Market-Provider": "bloomberg"}).status_code == 422


def test_a_vendor_without_details_leaves_it_unknown(client: TestClient, market: Any) -> None:
    market.results["details"] = None
    assert client.get(url("NOPE")).json()["isin"] is None


@pytest.mark.parametrize(
    "bad",
    ["T" * 21],
)
def test_a_too_long_ticker_is_422(client: TestClient, bad: str) -> None:
    assert client.get(url(bad)).status_code == 422


def test_a_too_long_query_is_422(client: TestClient) -> None:
    assert client.get(url(), params={"exchange": "E" * 21}).status_code == 422
    assert client.get(url(), params={"name": "n" * 201}).status_code == 422
    assert client.get(url(), params={"instrument_type": "t" * 51}).status_code == 422


def test_a_ticker_the_store_refuses_is_422(client: TestClient) -> None:
    assert client.get(url("%20")).status_code == 422
