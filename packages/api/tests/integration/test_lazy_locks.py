"""The locks and workers created on first use hold up in the running server."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx2 as httpx

PROGRESS = "/api/v1/users/me/import-progress/run-12345"
STATUS = "/api/v1/users/me/market/screener/status"
IDLE = {"stage": "reading", "done": 0, "total": 0}
WORKERS = 16


def _get_all(client: httpx.Client, url: str) -> list[httpx.Response]:
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(lambda _: client.get(url), range(WORKERS * 2)))


def test_import_progress_answers_idle_for_a_run_nobody_started(client: httpx.Client) -> None:
    response = client.get(PROGRESS)

    assert response.status_code == 200
    assert response.json() == IDLE


def test_import_progress_survives_simultaneous_first_requests(client: httpx.Client) -> None:
    responses = _get_all(client, PROGRESS)

    assert {r.status_code for r in responses} == {200}
    assert all(r.json() == IDLE for r in responses)


def test_the_screener_job_is_made_once_under_simultaneous_first_requests(
    client: httpx.Client,
) -> None:
    responses = _get_all(client, STATUS)

    assert {r.status_code for r in responses} == {200}
    assert len({r.json()["max_threads"] for r in responses}) == 1


def test_an_empty_account_opens_without_waiting_on_background_work(client: httpx.Client) -> None:
    created = client.post(
        "/api/v1/users/me/accounts",
        json={"name": f"Lazy {uuid4().hex[:8]}", "account_type": "ISA"},
    )
    assert created.status_code == 201

    listed = client.get("/api/v1/users/me/accounts")

    assert listed.status_code == 200
    assert any(a["id"] == created.json()["id"] for a in listed.json())
