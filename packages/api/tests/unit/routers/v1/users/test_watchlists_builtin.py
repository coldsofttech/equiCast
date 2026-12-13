from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import equicast.watchlists
import pytest
from equicast.market import Snapshot

from equicast_api._routers._v1._market._common import _get_screener_store, _get_screener_sync

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi.testclient import TestClient

URL = "/api/v1/users/me/watchlists/built-in"


class _Store:
    def rows_for(self, symbols: list[str]) -> dict[str, Any]:
        return {}

    def charted(self, market_cap_min: float) -> list[Any]:
        return []

    def query(self, screen: Any) -> Any:
        return SimpleNamespace(rows=[])


class _Sync:
    def look_up(self, symbols: list[str]) -> None:
        pass


@pytest.fixture(autouse=True)
def vendor(client: TestClient, market: Any, make_user: Callable[..., object]) -> None:
    make_user()
    client.app.dependency_overrides[_get_screener_store] = _Store  # type: ignore[attr-defined]
    client.app.dependency_overrides[_get_screener_sync] = _Sync  # type: ignore[attr-defined]
    market.snapshots = lambda symbols: [
        Snapshot(symbol=s, name=s, currency="GBP", price=10.0) for s in symbols
    ]


def test_a_user_without_holdings_has_an_empty_list(client: TestClient) -> None:
    assert client.get(URL).json()[0] == {
        "key": "holdings",
        "item_count": 0,
        "limit": None,
        "pro_locked": False,
    }
    assert client.get(f"{URL}/holdings/quotes").json() == []


def test_holdings_are_listed_once_across_accounts(client: TestClient) -> None:
    for name in ("ISA", "GIA"):
        account = client.post(
            "/api/v1/users/me/accounts", json={"name": name, "account_type": name}
        ).json()
        client.post(
            f"/api/v1/users/me/accounts/{account['id']}/holdings",
            json={"ticker": "AAPL", "name": "Apple", "quantity": 1},
        )
    assert client.get(URL).json()[0] == {
        "key": "holdings",
        "item_count": 1,
        "limit": None,
        "pro_locked": False,
    }
    (quote,) = client.get(f"{URL}/holdings/quotes").json()
    assert (quote["symbol"], quote["price"]) == ("AAPL", 10.0)


def test_a_list_is_counted_with_its_cap(client: TestClient) -> None:
    assert client.get(f"{URL}/winners/count").json() == {
        "key": "winners",
        "item_count": 0,
        "limit": 25,
        "pro_locked": False,
    }


def test_global_markets_are_not_converted(client: TestClient) -> None:
    quotes = client.get(f"{URL}/markets/quotes").json()
    assert (quotes[0]["symbol"], quotes[0]["instrument_type"]) == ("^GSPC", "INDEX")
    assert (quotes[0]["price"], quotes[0]["currency"]) == (10.0, "")


def test_the_ex_dividend_list_is_locked_without_the_addon(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(equicast.watchlists, "ex_dividends_soon", lambda *_: None)
    listed = {one["key"]: one["pro_locked"] for one in client.get(URL).json()}
    assert [key for key, locked in listed.items() if locked] == ["ex-dividend"]
    counted = client.get(f"{URL}/ex-dividend/count").json()
    assert (counted["pro_locked"], counted["item_count"]) == (True, None)
    assert client.get(f"{URL}/ex-dividend/quotes").status_code == 403


def test_only_holdings_going_ex_dividend_soon_are_listed(
    client: TestClient, market: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def licensed(symbols: list[str], ex_dividend: Any, today: Any) -> dict[str, str]:
        return {symbol: day for symbol in symbols if (day := ex_dividend(symbol))}

    monkeypatch.setattr(equicast.watchlists, "ex_dividends_soon", licensed)
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    for ticker in ("AAPL", "MSFT"):
        client.post(
            f"/api/v1/users/me/accounts/{account['id']}/holdings",
            json={"ticker": ticker, "quantity": 1},
        )
    soon = (datetime.now(UTC).date() + timedelta(days=3)).isoformat()
    market.ex_dividend = lambda symbol: soon if symbol == "MSFT" else ""
    (quote,) = client.get(f"{URL}/ex-dividend/quotes").json()
    assert (quote["symbol"], quote["ex_dividend_date"]) == ("MSFT", soon)
    movers = client.get(f"{URL}/movers/quotes", params={"account_id": account["id"] + 1})
    assert movers.json() == []


def test_a_list_that_does_not_exist_is_refused(client: TestClient) -> None:
    assert client.get(f"{URL}/nonsense/quotes").status_code == 422
