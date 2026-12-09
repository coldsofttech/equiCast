"""Setting and clearing an ISIN, and refreshing the community list."""

import json
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, urlparse

import pytest

if TYPE_CHECKING:
    from types import SimpleNamespace

    from fastapi.testclient import TestClient


VWRL = "IE00B3RBWM25"


def url(symbol: str = "VWRL", user_id: int = 1) -> str:
    return f"/api/v1/users/me/isin/{symbol}"


def issue(report_url: str) -> dict[str, str]:
    return dict(parse_qsl(urlparse(report_url).query))


def test_an_isin_can_be_set(client: TestClient, stores: SimpleNamespace) -> None:
    response = client.put(url(), json={"isin": VWRL.lower(), "exchange": "LSE"})
    assert response.status_code == 200
    assert response.json() == {"isin": VWRL, "source": "user", "report_url": None}
    assert stores.isins.resolve(1, "VWRL", "LSE").isin == VWRL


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
    assert stores.isins.resolve(2, "VWRL", "LSE").isin == VWRL


def test_clearing_with_a_blank_ticker_is_422(client: TestClient) -> None:
    assert client.delete(url("%20")).status_code == 422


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
