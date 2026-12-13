import pytest
from fastapi.testclient import TestClient

_PATH = "/api/v1/users/me/market/benchmark"
_HISTORY = {"dates": ["2026-01-02"], "open": [1.0], "high": [2.0], "low": [1.0], "close": [1.5]}


@pytest.mark.parametrize("available", [True, False])
def test_the_status_says_whether_it_is_unlocked(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, available: bool
) -> None:
    monkeypatch.setattr("equicast.benchmark_available", lambda: available, raising=False)

    assert client.get(_PATH).json() == {"available": available}


def test_the_index_history_is_returned(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("equicast.benchmark_history", lambda *_: _HISTORY, raising=False)

    assert client.get(f"{_PATH}/%5EGSPC/history").json() == _HISTORY


def test_without_the_addon_it_is_refused(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("equicast.benchmark_history", lambda *_: None, raising=False)

    assert client.get(f"{_PATH}/%5EGSPC/history").status_code == 403
