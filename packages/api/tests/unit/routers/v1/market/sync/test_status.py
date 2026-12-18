"""The market data sync's status and controls."""

from typing import TYPE_CHECKING, Any

import pytest
from equicast.errors import InvalidThreadsError
from equicast.market import MarketSyncStatus

from equicast_api._market_sync import get_market_sync

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/market/sync"


class FakeSync:
    def __init__(self) -> None:
        self.current = MarketSyncStatus("idle", 0, 0, 3, None, None, False, 0, 8, 5)
        self.can_start = True
        self.threads: list[int] = []
        self.searches = 0
        self.minutes: list[int] = []
        self.error: Exception | None = None

    def status(self) -> MarketSyncStatus:
        return self.current

    def start(self, force: bool = False) -> bool:
        return self.can_start

    def set_refresh_minutes(self, minutes: int) -> None:
        if self.error:
            raise self.error
        self.minutes.append(minutes)

    def hold_for_search(self) -> None:
        self.searches += 1

    def set_threads(self, count: int) -> None:
        if self.error:
            raise self.error
        self.threads.append(count)


@pytest.fixture
def sync(client: TestClient) -> FakeSync:
    fake = FakeSync()
    app: Any = client.app
    app.dependency_overrides[get_market_sync] = lambda: fake
    return fake


@pytest.fixture(autouse=True)
def _signed_in(make_user: Callable[[], object]) -> None:
    make_user()


def test_status_reports_progress(client: TestClient, sync: FakeSync) -> None:
    sync.current = MarketSyncStatus(
        "running", 4, 10, 0, "2026-12-17T10:00:00+00:00", None, True, 2, 8
    )
    body = client.get(f"{BASE}/status").json()
    assert body["state"] == "running"
    assert (body["done"], body["total"], body["threads"]) == (4, 10, 2)
    assert body["rate_limited"] is True
    assert body["last_completed"].startswith("2026-12-17T10:00:00")


def test_refresh_starts_or_conflicts(client: TestClient, sync: FakeSync) -> None:
    assert client.post(f"{BASE}/refresh").status_code == 202
    sync.can_start = False
    assert client.post(f"{BASE}/refresh").status_code == 409


def test_threads_are_set_or_refused(client: TestClient, sync: FakeSync) -> None:
    assert client.put(f"{BASE}/threads", json={"threads": 3}).status_code == 204
    assert sync.threads == [3]
    sync.error = InvalidThreadsError("too many")
    assert client.put(f"{BASE}/threads", json={"threads": 99}).status_code == 422


def test_refresh_minutes_are_set_or_refused(client: TestClient, sync: FakeSync) -> None:
    from equicast.errors import InvalidRefreshIntervalError

    assert client.get(f"{BASE}/status").json()["refresh_minutes"] == 5
    assert client.put(f"{BASE}/refresh-minutes", json={"minutes": 2}).status_code == 204
    assert sync.minutes == [2]
    sync.error = InvalidRefreshIntervalError("no")
    assert client.put(f"{BASE}/refresh-minutes", json={"minutes": 3}).status_code == 422
    assert client.put(f"{BASE}/refresh-minutes", json={"minutes": 0}).status_code == 422


def test_an_open_search_holds_the_sync(client: TestClient, sync: FakeSync) -> None:
    assert client.post(f"{BASE}/search-active").status_code == 204
    assert sync.searches == 1
