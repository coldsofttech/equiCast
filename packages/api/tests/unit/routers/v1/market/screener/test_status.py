"""The Screener's status and what a refresh reports."""

from typing import TYPE_CHECKING, Any

import pytest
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


def test_the_status_of_an_idle_screener(client: TestClient, sync: FakeSync) -> None:
    assert client.get(f"{BASE}/screener/status").json() == {
        "state": "idle",
        "done": 0,
        "total": 0,
        "ready": 0,
        "last_completed": None,
        "refresh_mode": "daily",
        "error": "",
        "rate_limited": False,
        "resume_in": 0,
        "phase": "prices",
        "threads": 0,
        "max_threads": 1,
        "growth": 0,
        "in_scope": 0,
    }


def test_the_status_counts_the_securities_in_scope(
    client: TestClient, sync: FakeSync, store: FakeStore
) -> None:
    sync.current = SyncStatus("idle", 0, 0, None, "daily", 500)
    assert client.get(f"{BASE}/screener/status").json()["in_scope"] == 500
    store.in_scope = {"AAPL", "MSFT"}
    assert client.get(f"{BASE}/screener/status").json()["in_scope"] == 2


def test_the_status_of_a_running_refresh(client: TestClient, sync: FakeSync) -> None:
    sync.current = SyncStatus(
        "running",
        400,
        29000,
        1_772_000_000.0,
        "weekly",
        28500,
        phase="profiles",
        threads=4,
        max_threads=8,
    )
    body = client.get(f"{BASE}/screener/status").json()
    assert (body["state"], body["done"], body["total"], body["ready"]) == (
        "running",
        400,
        29000,
        28500,
    )
    assert (body["refresh_mode"], body["phase"], body["threads"], body["max_threads"]) == (
        "weekly",
        "profiles",
        4,
        8,
    )
    assert body["last_completed"].startswith("2026-02-")
    assert body["last_completed"].endswith(("Z", "+00:00"))
