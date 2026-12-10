"""Reading and saving a user's Screener scope."""

from typing import TYPE_CHECKING, Any

import pytest
from equicast.market import Snapshot
from equicast.screener import Listing, ScreenerStore, SyncStatus

from equicast_api._routers._v1._market._common import _get_screener_store, _get_screener_sync

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from fastapi.testclient import TestClient


LISTINGS = [
    Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD"),
    Listing("MSFT", "Microsoft", "EQUITY", "NMS", "us", "USD"),
    Listing("SHEL.L", "Shell plc", "EQUITY", "LSE", "gb", "GBP"),
    Listing("VWRL.L", "Vanguard FTSE All-World", "ETF", "LSE", "gb", "GBP"),
]


class FakeSync:
    def __init__(self) -> None:
        self.current: Any = SyncStatus("idle", 0, 0, None, "daily", 0)
        self.started = 0
        self.stopped = 0
        self.speed: float | None = None

    def status(self) -> Any:
        return self.current

    def start(self, *, lookups_only: bool = False) -> bool:
        self.started += 1
        return True

    def stop(self, *, wait: float | None = None) -> None:
        self.stopped += 1

    def lookup_speed(self) -> float | None:
        return self.speed


@pytest.fixture
def store(tmp_path: Path) -> ScreenerStore:
    found = ScreenerStore(tmp_path / "screener.db")
    found._sync_listings(LISTINGS)
    found._apply(
        ["AAPL", "MSFT", "SHEL.L", "VWRL.L"],
        [
            Snapshot("AAPL", price=200.0, market_cap=3e12, currency="USD", sector="Technology"),
            Snapshot("MSFT", price=400.0, market_cap=3.1e12, currency="USD", sector="Technology"),
            Snapshot("SHEL.L", price=27.0, market_cap=2e11, currency="GBP", sector="Energy"),
            Snapshot("VWRL.L", price=130.0, market_cap=9e10, currency="GBP"),
        ],
        {"USD": 1.0, "GBP": 1.25},
        now=100.0,
    )
    return found


@pytest.fixture
def sync(client: TestClient, store: ScreenerStore) -> FakeSync:
    fake = FakeSync()
    client.app.dependency_overrides[_get_screener_store] = lambda: store  # type: ignore[attr-defined]
    client.app.dependency_overrides[_get_screener_sync] = lambda: fake  # type: ignore[attr-defined]
    return fake


@pytest.fixture
def user_id(make_user: Callable[..., Any]) -> int:
    return int(make_user().id)


def base(user_id: int) -> str:
    return "/api/v1/users/me/market/screener/scope"


def test_a_user_who_has_not_chosen_starts_with_the_largest_of_their_country(
    client: TestClient, sync: FakeSync, user_id: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Windows reads its own region setting first; use the environment, as on Linux and macOS.
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.delenv("LC_ALL", raising=False)
    monkeypatch.setenv("LANG", "en_GB.UTF-8")
    monkeypatch.setattr("locale.getlocale", lambda: (None, None))

    body = client.get(base(user_id)).json()

    assert body == {
        "everything": False,
        "rules": [{"field": "region", "values": ["gb"]}],
        "limit": 3000,
        "growth_years": 1,
        "saved": False,
    }


def test_a_saved_scope_is_returned_as_saved(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    rules = [{"field": "type", "values": ["ETF"]}]

    saved = client.put(base(user_id), json={"everything": False, "rules": rules, "limit": None})
    body = client.get(base(user_id)).json()

    assert saved.status_code == 200
    assert body == {
        "everything": False,
        "rules": rules,
        "limit": None,
        "growth_years": 1,
        "saved": True,
    }


def test_growth_years_are_saved_and_must_be_from_1_to_10(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    saved = client.put(base(user_id), json={"growth_years": 5})

    assert saved.status_code == 200
    assert client.get(base(user_id)).json()["growth_years"] == 5
    assert client.put(base(user_id), json={"growth_years": 11}).status_code == 422
    assert client.put(base(user_id), json={"growth_years": 0}).status_code == 422


def test_saving_a_wider_scope_starts_the_lookups(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    client.put(base(user_id), json={"rules": [{"field": "region", "values": ["us"]}]})

    assert (sync.started, sync.stopped) == (1, 0)


def test_saving_a_scope_with_nothing_new_starts_nothing(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    client.put(base(user_id), json={"rules": []})

    assert sync.started == 0
