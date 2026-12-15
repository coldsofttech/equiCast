"""Reading how far a running import preview is."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_api._routers._v1._users._accounts._imports._progress import _forget, _reporter

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

URL = "/api/v1/users/me/import-progress/run-12345"
IDLE = {"stage": "reading", "done": 0, "total": 0}


def test_progress_is_only_shown_to_its_own_user(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    user = make_user()
    _reporter(user.id, "run-12345")("tickers", 3, 9)
    _reporter(user.id + 1, "run-12345")("rates", 1, 2)

    assert client.get(URL).json() == {"stage": "tickers", "done": 3, "total": 9}

    _forget(user.id, "run-12345")
    _forget(user.id + 1, "run-12345")
    assert client.get(URL).json() == IDLE


def test_a_finished_preview_leaves_no_progress(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    body = {
        "source": "auto",
        "content": "ticker,no_of_shares,average_price\nAAPL,2,100\n",
        "progress_id": "run-12345",
    }

    response = client.post(f"/api/v1/users/me/accounts/{account['id']}/imports", json=body)

    assert response.status_code == 200
    assert client.get(URL).json() == IDLE
