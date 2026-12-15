"""Previewing and committing an import of positions."""

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


CSV = "ticker,no_of_shares,average_price\nAAPL,2,100\nMSFT,1,50\nbad,x,1\n"


@pytest.fixture
def ids(client: TestClient, make_user) -> tuple[int, int]:  # type: ignore[no-untyped-def]
    user = make_user()
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    return int(user.id), int(account["id"])


def preview_url(ids: tuple[int, int]) -> str:
    return f"/api/v1/users/me/accounts/{ids[1]}/imports"


def commit_url(ids: tuple[int, int], import_id: str) -> str:
    return f"/api/v1/users/me/imports/{import_id}/commit"


def holdings(client: TestClient, ids: tuple[int, int]) -> dict[str, tuple[float, float]]:
    rows = client.get(f"/api/v1/users/me/accounts/{ids[1]}/holdings").json()
    return {row["ticker"]: (row["quantity"], row["average_price"]) for row in rows}


def preview(client: TestClient, ids: tuple[int, int], content: str = CSV):  # type: ignore[no-untyped-def]
    return client.post(preview_url(ids), json={"source": "average_price", "content": content})


def test_a_preview_lists_positions_and_bad_rows_and_saves_nothing(
    client: TestClient, ids: tuple[int, int]
) -> None:
    response = preview(client, ids)

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "average_price"
    assert [p["ticker"] for p in body["positions"]] == ["AAPL", "MSFT"]
    assert body["positions"][0] == {
        "ticker": "AAPL",
        "add_quantity": 2,
        "add_average_price": 100,
        "quantity": 2,
        "average_price": 100,
        "existing": False,
        "pie_id": 0,
        "currency": "",
        "fx_rate": 1.0,
        "original_price": 100.0,
    }
    assert [(r["row_number"], r["ticker"]) for r in body["invalid_rows"]] == [(4, "bad")]
    assert holdings(client, ids) == {}


def test_a_commit_writes_every_position(client: TestClient, ids: tuple[int, int]) -> None:
    import_id = preview(client, ids).json()["import_id"]

    response = client.post(commit_url(ids, import_id), json={})

    assert response.status_code == 200
    assert [p["ticker"] for p in response.json()["positions"]] == ["AAPL", "MSFT"]
    assert holdings(client, ids) == {"AAPL": (2, 100), "MSFT": (1, 50)}


def test_a_commit_can_take_only_chosen_tickers(client: TestClient, ids: tuple[int, int]) -> None:
    import_id = preview(client, ids).json()["import_id"]

    response = client.post(commit_url(ids, import_id), json={"tickers": ["msft"]})

    assert response.status_code == 200
    assert holdings(client, ids) == {"MSFT": (1, 50)}


def test_a_ticker_not_in_the_file_is_refused(client: TestClient, ids: tuple[int, int]) -> None:
    import_id = preview(client, ids).json()["import_id"]

    response = client.post(commit_url(ids, import_id), json={"tickers": ["TSLA"]})

    assert response.status_code == 422
    assert holdings(client, ids) == {}


def test_a_file_cannot_be_imported_twice(client: TestClient, ids: tuple[int, int]) -> None:
    first = preview(client, ids).json()["import_id"]
    second = preview(client, ids).json()["import_id"]
    client.post(commit_url(ids, first), json={})

    assert preview(client, ids).status_code == 409
    assert client.post(commit_url(ids, second), json={}).status_code == 409


def test_an_unknown_import_is_not_found(client: TestClient, ids: tuple[int, int]) -> None:
    assert client.post(commit_url(ids, "nope"), json={}).status_code == 404


def test_an_unknown_account_is_not_found(client: TestClient, ids: tuple[int, int]) -> None:
    response = client.post(
        "/api/v1/users/me/accounts/999/imports",
        json={"source": "average_price", "content": CSV},
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"source": "nope", "content": CSV},
        {"source": "average_price", "content": "ticker,average_price\nAAPL,1\n"},
    ],
)
def test_an_unusable_file_is_unprocessable(
    client: TestClient, ids: tuple[int, int], body: dict[str, str]
) -> None:
    assert client.post(preview_url(ids), json=body).status_code == 422


def test_a_commit_lists_the_tickers_the_market_has_no_data_for(
    client: TestClient, ids: tuple[int, int]
) -> None:
    import_id = preview(client, ids).json()["import_id"]
    body = client.post(commit_url(ids, import_id), json={}).json()
    assert body["delisted"] == ["AAPL", "MSFT"]
