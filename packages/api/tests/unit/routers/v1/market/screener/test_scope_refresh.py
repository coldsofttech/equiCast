"""How saving a scope affects a refresh, and the scope's options and preview."""

from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast

import pytest
from equicast.market import Snapshot
from equicast.screener import Listing, ScreenerStore, SyncStatus

from equicast_api._routers._v1._market._common import _get_screener_store, _get_screener_sync
from equicast_api._routers._v1._market._screener import _scope as module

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


def test_a_refresh_on_its_first_step_is_left_alone(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    sync.current = SyncStatus("running", 1, 10, None, "daily", 0, phase="prices")

    client.put(base(user_id), json={"everything": True})

    assert (sync.started, sync.stopped) == (0, 0)


def test_a_refresh_on_its_second_step_is_stopped_and_started_again(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    sync.current = SyncStatus("running", 1, 10, None, "daily", 0, phase="profiles")

    client.put(base(user_id), json={"everything": True})

    assert (sync.started, sync.stopped) == (1, 1)


def test_fewer_growth_years_end_a_second_step_still_on_the_longer_period(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    client.put(base(user_id), json={"growth_years": 3})
    sync.started = sync.stopped = 0
    sync.current = SyncStatus("running", 1, 10, None, "daily", 0, phase="profiles")

    client.put(base(user_id), json={"growth_years": 1})

    assert (sync.started, sync.stopped) == (1, 1)


@pytest.mark.parametrize(
    "body",
    [
        {"rules": [{"field": "colour", "values": ["red"]}]},
        {"rules": [{"field": "region", "values": []}]},
        {"limit": 0},
    ],
)
def test_an_invalid_scope_is_422(
    client: TestClient, sync: FakeSync, user_id: int, body: dict[str, Any]
) -> None:
    assert client.put(base(user_id), json=body).status_code == 422
    assert client.post(f"{base(user_id)}/preview", json=body).status_code == 422


def test_the_options_count_each_value(client: TestClient, sync: FakeSync, user_id: int) -> None:
    body = client.get(f"{base(user_id)}/options").json()

    fields = {item["field"]: item["values"] for item in body["fields"]}
    assert body["total"] == 4
    assert body["details_ready"] is True
    assert fields["region"] == [{"value": "gb", "count": 2}, {"value": "us", "count": 2}]
    assert fields["sector"][0] == {"value": "Technology", "count": 2}
    assert "tickers" not in fields


def test_the_preview_counts_and_estimates_from_the_default_speed(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    body = client.post(
        f"{base(user_id)}/preview", json={"rules": [{"field": "region", "values": ["us"]}]}
    ).json()

    assert body == {"total": 4, "in_scope": 2, "to_download": 2, "seconds": 0}


def test_the_preview_estimates_from_the_measured_speed(
    client: TestClient, sync: FakeSync, user_id: int
) -> None:
    sync.speed = 0.5

    body = client.post(f"{base(user_id)}/preview", json={"everything": True}).json()

    assert (body["in_scope"], body["seconds"]) == (4, 8)


def test_a_waiting_refresh_is_stopped_before_it_starts_again(sync: FakeSync) -> None:
    sync.current = SimpleNamespace(state="running", phase="waiting")

    module._look_up_now(cast("Any", sync))

    assert (sync.started, sync.stopped) == (1, 1)
