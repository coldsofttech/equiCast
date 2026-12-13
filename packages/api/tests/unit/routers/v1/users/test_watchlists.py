from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from equicast.errors import MarketDataError
from equicast.market import Snapshot

from equicast_api._routers._v1._market._common import _get_screener_store, _get_screener_sync

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi.testclient import TestClient

URL = "/api/v1/users/me/watchlists"


class _Store:
    def rows_for(self, symbols: list[str]) -> dict[str, Any]:
        return {}


class _Sync:
    def __init__(self) -> None:
        self.looked_up: list[list[str]] = []

    def look_up(self, symbols: list[str]) -> None:
        self.looked_up.append(list(symbols))


@pytest.fixture
def sync(client: TestClient, market: Any, make_user: Callable[..., object]) -> _Sync:
    make_user()
    fake = _Sync()
    client.app.dependency_overrides[_get_screener_store] = _Store  # type: ignore[attr-defined]
    client.app.dependency_overrides[_get_screener_sync] = lambda: fake  # type: ignore[attr-defined]
    market.snapshots = lambda symbols: [
        Snapshot(symbol=s, name=s, currency="GBP", price=10.0) for s in symbols
    ]
    return fake


def _default(client: TestClient) -> int:
    return int(client.get(URL).json()[0]["id"])


def test_adding_keeps_the_price_and_starts_the_chart(client: TestClient, sync: _Sync) -> None:
    added = client.post(f"{URL}/items", json={"symbols": ["aapl"]})
    assert added.json() == [{"watchlist_id": _default(client), "symbols": []}]
    (item,) = client.get(f"{URL}/{_default(client)}/items").json()
    assert (item["symbol"], item["added_price"]) == ("AAPL", 10.0)
    assert sync.looked_up == [["AAPL"]]


def test_adding_works_without_the_vendor(client: TestClient, market: Any, sync: _Sync) -> None:
    def fail(symbols: list[str]) -> list[Snapshot]:
        raise MarketDataError("down")

    market.snapshots = fail
    assert client.post(f"{URL}/items", json={"symbols": ["AAPL"]}).status_code == 200
    assert client.get(f"{URL}/{_default(client)}/items").json()[0]["added_price"] is None
    assert client.get(f"{URL}/{_default(client)}/quotes").status_code == 502


def test_quotes_mark_a_missing_chart_as_pending(client: TestClient, sync: _Sync) -> None:
    client.post(f"{URL}/items", json={"symbols": ["AAPL"]})
    (quote,) = client.get(f"{URL}/{_default(client)}/quotes").json()
    assert (quote["price"], quote["history_pending"]) == (10.0, True)
    assert sync.looked_up[-1] == ["AAPL"]


def test_a_list_with_symbols_is_deleted_only_when_confirmed(
    client: TestClient, sync: _Sync
) -> None:
    new = client.post(URL, json={"name": "Tech"}).json()["id"]
    client.post(f"{URL}/items", json={"symbols": ["AAPL"], "watchlist_ids": [new]})
    assert client.delete(f"{URL}/{new}").status_code == 409
    assert client.delete(f"{URL}/{new}?confirm=true").status_code == 204


@pytest.mark.parametrize(("body", "status"), [({"name": "watchlist"}, 409), ({"name": " "}, 422)])
def test_bad_names_are_refused(
    client: TestClient, sync: _Sync, body: dict[str, str], status: int
) -> None:
    client.get(URL)
    assert client.post(URL, json=body).status_code == status


def test_an_unknown_list_is_not_found(client: TestClient, sync: _Sync) -> None:
    assert client.get(f"{URL}/99/items").status_code == 404


def test_memberships_name_the_lists_holding_each_symbol(client: TestClient, sync: _Sync) -> None:
    new = client.post(URL, json={"name": "Tech"}).json()["id"]
    default = _default(client)
    client.post(f"{URL}/items", json={"symbols": ["AAPL"], "watchlist_ids": [default, new]})
    assert client.get(f"{URL}/memberships").json() == {"AAPL": [default, new]}


def test_the_default_list_can_be_renamed_but_not_deleted(client: TestClient, sync: _Sync) -> None:
    url = f"{URL}/{_default(client)}"
    assert client.patch(url, json={"name": "Other"}).status_code == 200
    assert client.delete(f"{url}?confirm=true").status_code == 409
