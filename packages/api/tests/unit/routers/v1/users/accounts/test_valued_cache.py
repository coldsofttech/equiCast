import time

import pytest
from fastapi.testclient import TestClient

from equicast_api._routers._v1._users._accounts import _valued_cache

URL = "/api/v1/users/me/accounts/page"


@pytest.fixture
def user_id(make_user) -> int:  # type: ignore[no-untyped-def]
    return int(make_user().id)


def test_valuations_are_built_once_while_fresh() -> None:
    calls: list[int] = []

    def build() -> list:  # type: ignore[type-arg]
        calls.append(1)
        return []

    _valued_cache._cached(1, build)
    _valued_cache._cached(1, build)
    assert len(calls) == 1


def test_clearing_forces_a_rebuild() -> None:
    calls: list[int] = []

    def build() -> list:  # type: ignore[type-arg]
        calls.append(1)
        return []

    _valued_cache._cached(1, build)
    _valued_cache._clear()
    _valued_cache._cached(1, build)
    assert len(calls) == 2


def test_old_valuations_are_rebuilt(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[int] = []
    clock = iter([0.0, 0.0, 100.0, 100.0])
    monkeypatch.setattr(time, "monotonic", lambda: next(clock))

    def build() -> list:  # type: ignore[type-arg]
        calls.append(1)
        return []

    _valued_cache._cached(1, build)
    _valued_cache._cached(1, build)
    assert len(calls) == 2


def test_a_new_account_shows_in_the_next_value_sort(client: TestClient, user_id: int) -> None:
    client.post("/api/v1/users/me/accounts", json={"name": "A", "account_type": "ISA"})
    assert client.get(URL, params={"sort": "value"}).json()["total"] == 1
    client.post("/api/v1/users/me/accounts", json={"name": "B", "account_type": "ISA"})
    body = client.get(URL, params={"sort": "value"}).json()
    assert (body["total"], len(body["items"])) == (2, 2)
