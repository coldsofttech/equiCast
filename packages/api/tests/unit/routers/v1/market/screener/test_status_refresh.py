"""Starting, resetting and tuning a Screener refresh."""

from typing import TYPE_CHECKING, Any

import pytest
from equicast.errors import ScreenerInputError
from equicast.screener import SyncStatus

from equicast_api._routers._v1._market._common import _get_screener_store, _get_screener_sync

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


BASE = "/api/v1/users/me/market"


class FakeSync:
    def __init__(self) -> None:
        self.current = SyncStatus("idle", 0, 0, None, "daily", 0)
        self.started: list[bool] = []
        self.stops: list[float | None] = []
        self.events: list[str] | None = None
        self.due_starts = 0
        self.can_start = True
        self.modes: list[str] = []
        self.threads: list[int] = []
        self.thread_error: Exception | None = None

    def status(self) -> SyncStatus:
        return self.current

    def stop(self, *, wait: float | None = None) -> None:
        self.stops.append(wait)
        if self.events is not None:
            self.events.append("stop")

    def start(self, force: bool = False) -> bool:
        self.started.append(force)
        if self.events is not None:
            self.events.append("start")
        return self.can_start

    def restart_if_recreated(self) -> bool:
        self.due_starts += 1
        return False

    def set_refresh_mode(self, mode: str) -> None:
        self.modes.append(mode)

    def set_threads(self, count: int) -> None:
        if self.thread_error:
            raise self.thread_error
        self.threads.append(count)


class FakeStore:
    def scope_options(self) -> Any:
        from types import SimpleNamespace

        return SimpleNamespace(fields={"region": [("us", 1)]})

    def __init__(self) -> None:
        self.in_scope: set[str] | None = None
        self.events: list[str] = []

    def scope_symbols(self, scope: Any, ready_only: bool = False) -> set[str] | None:
        return self.in_scope

    def clear(self) -> None:
        self.events.append("clear")

    def regions(self) -> set[str]:
        return {"us"}


@pytest.fixture
def store(client: TestClient) -> FakeStore:
    fake = FakeStore()
    client.app.dependency_overrides[_get_screener_store] = lambda: fake  # type: ignore[attr-defined]
    return fake


@pytest.fixture
def sync(client: TestClient, store: FakeStore) -> FakeSync:
    fake = FakeSync()
    client.app.dependency_overrides[_get_screener_sync] = lambda: fake  # type: ignore[attr-defined]
    return fake


def test_a_failed_refresh_reports_why_cut_to_two_hundred_characters(
    client: TestClient, sync: FakeSync
) -> None:
    sync.current = SyncStatus(
        "failed",
        1,
        2,
        None,
        "daily",
        0,
        error="e" * 500,
        rate_limited=True,
        resume_in=30,
        phase="waiting",
    )
    body = client.get(f"{BASE}/screener/status").json()
    assert body["state"] == "failed"
    assert body["error"] == "e" * 200
    assert (body["rate_limited"], body["resume_in"], body["phase"]) == (True, 30, "waiting")


def test_a_zero_completion_time_means_never(client: TestClient, sync: FakeSync) -> None:
    sync.current = SyncStatus("idle", 0, 0, 0.0, "daily", 0)
    assert client.get(f"{BASE}/screener/status").json()["last_completed"] is None


def test_a_refresh_is_started_by_force(client: TestClient, sync: FakeSync) -> None:
    response = client.post(f"{BASE}/screener/refresh")
    assert response.status_code == 202
    assert response.content == b""
    assert sync.started == [True]


def test_a_refresh_while_one_runs_is_409(client: TestClient, sync: FakeSync) -> None:
    sync.can_start = False
    response = client.post(f"{BASE}/screener/refresh")
    assert response.status_code == 409
    assert response.json()["detail"] == "a refresh is already running"


@pytest.mark.parametrize("mode", ["daily", "weekly", "manual"])
def test_the_refresh_mode_is_passed_on(client: TestClient, sync: FakeSync, mode: str) -> None:
    assert client.put(f"{BASE}/screener/refresh-mode", json={"mode": mode}).status_code == 204
    assert sync.modes == [mode]


@pytest.mark.parametrize("body", [{"mode": "hourly"}, {"mode": ""}, {}])
def test_an_unknown_refresh_mode_is_422(
    client: TestClient, sync: FakeSync, body: dict[str, str]
) -> None:
    assert client.put(f"{BASE}/screener/refresh-mode", json=body).status_code == 422
    assert sync.modes == []


@pytest.mark.parametrize("count", [0, 1, 8, 1024])
def test_the_thread_count_is_passed_on(client: TestClient, sync: FakeSync, count: int) -> None:
    assert client.put(f"{BASE}/screener/threads", json={"threads": count}).status_code == 204
    assert sync.threads == [count]


@pytest.mark.parametrize("count", [-1, 1025, "many"])
def test_a_thread_count_out_of_range_is_422(client: TestClient, sync: FakeSync, count: Any) -> None:
    assert client.put(f"{BASE}/screener/threads", json={"threads": count}).status_code == 422
    assert sync.threads == []


def test_more_threads_than_the_computer_allows_is_422(client: TestClient, sync: FakeSync) -> None:
    sync.thread_error = ScreenerInputError("threads must be between 0 and 8")
    response = client.put(f"{BASE}/screener/threads", json={"threads": 100})
    assert response.status_code == 422
    assert response.json()["detail"] == "threads must be between 0 and 8"


def test_the_status_asks_the_sync_to_restart_a_recreated_cache(
    client: TestClient, sync: FakeSync
) -> None:
    assert client.get(f"{BASE}/screener/status").status_code == 200

    assert sync.due_starts == 1


def test_a_reset_stops_clears_and_downloads_again(
    client: TestClient, sync: FakeSync, store: FakeStore
) -> None:
    sync.events = store.events
    response = client.post(f"{BASE}/screener/reset")
    assert response.status_code == 202
    assert response.content == b""
    assert store.events == ["stop", "clear", "start"]
    assert sync.started == [True]
    assert len(sync.stops) == 1
    assert sync.stops[0] is not None
