import json
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qsl, urlparse

import pytest
from equicast_market import InstrumentDetails, MarketDataError
from fastapi.testclient import TestClient

from equicast_api.routers.v1.users import isin as module

VWRL = "IE00B3RBWM25"
APPLE = "US0378331005"


def url(symbol: str = "VWRL", user_id: int = 1) -> str:
    return f"/api/v1/users/{user_id}/isin/{symbol}"


def issue(report_url: str) -> dict[str, str]:
    return dict(parse_qsl(urlparse(report_url).query))


def test_the_dependency_builds_one_store_per_process() -> None:
    module.get_isin_store.cache_clear()
    assert module.get_isin_store() is module.get_isin_store()


# --- resolving ----------------------------------------------------------------------------------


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


# --- setting ------------------------------------------------------------------------------------


def test_an_isin_can_be_set(client: TestClient, stores: SimpleNamespace) -> None:
    response = client.put(url(), json={"isin": VWRL.lower(), "exchange": "LSE"})
    assert response.status_code == 200
    assert response.json() == {"isin": VWRL, "source": "user", "report_url": None}
    assert stores.isins.resolve(1, "VWRL", "LSE").isin == VWRL  # type: ignore[union-attr]


def test_setting_with_report_returns_the_issue_link(client: TestClient) -> None:
    body = client.put(
        url(),
        json={
            "isin": VWRL,
            "exchange": "LSE",
            "report": True,
            "name": "Vanguard FTSE",
            "instrument_type": "ETF",
        },
    ).json()
    fields = issue(body["report_url"])
    assert f"| ISIN (if known) | {VWRL} |" in fields["body"]
    assert "has not been verified" in fields["body"]


def test_setting_without_report_has_no_link(client: TestClient) -> None:
    assert client.put(url(), json={"isin": VWRL}).json()["report_url"] is None


@pytest.mark.parametrize("isin", ["", "IE00B3RBWM26", "IE00B3RBWM2", "not an isin"])
def test_an_invalid_isin_is_422_and_stores_nothing(
    client: TestClient, stores: SimpleNamespace, isin: str
) -> None:
    assert client.put(url(), json={"isin": isin}).status_code == 422
    assert stores.isins.resolve(1, "VWRL", "") is None


def test_a_too_long_isin_is_422(client: TestClient) -> None:
    assert client.put(url(), json={"isin": "I" * 13}).status_code == 422


def test_setting_needs_an_isin(client: TestClient) -> None:
    assert client.put(url(), json={}).status_code == 422


# --- clearing -----------------------------------------------------------------------------------


def test_an_isin_can_be_cleared(client: TestClient, stores: SimpleNamespace) -> None:
    stores.isins.set_override(1, "VWRL", "LSE", VWRL)
    response = client.delete(url(), params={"exchange": "LSE"})
    assert response.status_code == 204
    assert response.content == b""
    assert stores.isins.resolve(1, "VWRL", "LSE") is None


def test_clearing_what_was_never_set_is_404(client: TestClient) -> None:
    response = client.delete(url())
    assert response.status_code == 404
    assert response.json()["detail"] == "no ISIN set for this ticker"


def test_clearing_is_per_exchange(client: TestClient, stores: SimpleNamespace) -> None:
    stores.isins.set_override(1, "VWRL", "LSE", VWRL)
    assert client.delete(url(), params={"exchange": "AMS"}).status_code == 404
    assert client.delete(url(), params={"exchange": "LSE"}).status_code == 204


def test_clearing_only_touches_that_user(client: TestClient, stores: SimpleNamespace) -> None:
    stores.isins.set_override(2, "VWRL", "LSE", VWRL)
    assert client.delete(url(user_id=1), params={"exchange": "LSE"}).status_code == 404
    assert stores.isins.resolve(2, "VWRL", "LSE").isin == VWRL  # type: ignore[union-attr]


def test_clearing_with_a_blank_ticker_is_422(client: TestClient) -> None:
    assert client.delete(url("%20")).status_code == 422


# --- the community list -------------------------------------------------------------------------


def test_the_community_list_can_be_refreshed(
    client: TestClient, stores: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    from email.message import Message

    class Reply:
        headers = Message()

        def __enter__(self) -> Reply:
            return self

        def __exit__(self, *exc: object) -> None:
            return None

        def read(self, size: int = -1) -> bytes:
            return json.dumps({"overrides": {"VWRL|LSE": VWRL}}).encode()

    monkeypatch.setattr("urllib.request.urlopen", lambda request, timeout=None: Reply())
    assert client.post("/api/v1/isin/community/refresh").json() == {"updated": True}
    assert stores.isin_list.lookup("VWRL", "LSE") == VWRL


def test_a_failed_refresh_reports_false(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def offline(request: object, timeout: object = None) -> None:
        raise OSError("offline")

    monkeypatch.setattr("urllib.request.urlopen", offline)
    assert client.post("/api/v1/isin/community/refresh").json() == {"updated": False}
