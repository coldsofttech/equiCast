from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx2 as httpx
import pytest

FIXTURES = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "imports" / "generic"


def _csv(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture
def account_url(client: httpx.Client) -> str:
    """The URL of a new, empty account, so every test imports into its own."""
    response = client.post(
        "/api/v1/users/me/accounts",
        json={"name": f"Import {uuid4().hex[:8]}", "account_type": "ISA"},
    )
    assert response.status_code == 201
    return f"/api/v1/users/me/accounts/{response.json()['id']}"


def _preview(
    client: httpx.Client, account_url: str, name: str, source: str = "auto"
) -> httpx.Response:
    return client.post(f"{account_url}/imports", json={"source": source, "content": _csv(name)})


def _commit(client: httpx.Client, import_id: str, **body: object) -> httpx.Response:
    return client.post(f"/api/v1/users/me/imports/{import_id}/commit", json=body)


def _planned(body: dict[str, Any]) -> dict[str, tuple[float, float]]:
    """The previewed positions as (quantity, average price), the price in the base currency."""
    return {p["ticker"]: (p["quantity"], p["average_price"]) for p in body["positions"]}


def _assert_held(
    actual: dict[str, tuple[float, float]], expected: dict[str, tuple[float, float]]
) -> None:
    assert actual.keys() == expected.keys()
    for ticker, (quantity, average_price) in expected.items():
        _assert_position(actual[ticker], quantity, average_price)


def _assert_position(actual: tuple[float, float], quantity: float, average_price: float) -> None:
    assert actual[0] == quantity
    assert actual[1] == pytest.approx(average_price)


def _held(client: httpx.Client, account_url: str) -> dict[str, tuple[float, float]]:
    rows = client.get(f"{account_url}/holdings").json()
    return {row["ticker"]: (row["quantity"], row["average_price"]) for row in rows}


def test_average_price_file_is_previewed_without_saving(
    client: httpx.Client, account_url: str
) -> None:
    response = _preview(client, account_url, "generic-average-price.csv")

    assert response.status_code == 200
    body = response.json()
    assert (body["source"], body["kind"]) == ("average_price", "positions")
    assert [p["ticker"] for p in body["positions"]] == [
        "AAPL",
        "MSFT",
        "VOD.L",
        "VWRL.L",
        "AMZN",
    ]
    aapl = body["positions"][0]
    assert aapl["quantity"] == 15
    # Prices are converted to the base currency at the day's rate, so check them against it.
    assert aapl["original_price"] == pytest.approx((10 * 150.25 + 5 * 170.00) / 15)
    assert aapl["average_price"] == pytest.approx(aapl["original_price"] * aapl["fx_rate"])
    assert aapl["existing"] is False
    assert _held(client, account_url) == {}


def test_unusable_average_price_rows_are_reported(client: httpx.Client, account_url: str) -> None:
    body = _preview(client, account_url, "generic-average-price.csv").json()

    assert [(r["row_number"], r["ticker"]) for r in body["invalid_rows"]] == [
        (8, "TSLA"),
        (9, "NVDA"),
        (10, None),
    ]


def test_committing_average_prices_saves_the_holdings(
    client: httpx.Client, account_url: str
) -> None:
    preview = _preview(client, account_url, "generic-average-price.csv").json()

    response = _commit(client, preview["import_id"])

    assert response.status_code == 200
    assert len(response.json()["positions"]) == 5
    held = _held(client, account_url)
    assert set(held) == {"AAPL", "MSFT", "VOD.L", "VWRL.L", "AMZN"}
    _assert_held(held, _planned(preview))
    assert held["MSFT"][0] == 5
    assert held["VOD.L"][0] == 500


def test_only_the_chosen_tickers_are_committed(client: httpx.Client, account_url: str) -> None:
    preview = _preview(client, account_url, "generic-average-price.csv").json()

    response = _commit(client, preview["import_id"], tickers=["MSFT", "VWRL.L"])

    assert response.status_code == 200
    planned = _planned(preview)
    _assert_held(_held(client, account_url), {"MSFT": planned["MSFT"], "VWRL.L": planned["VWRL.L"]})


def test_a_ticker_not_in_the_file_is_unprocessable(client: httpx.Client, account_url: str) -> None:
    import_id = _preview(client, account_url, "generic-average-price.csv").json()["import_id"]

    response = _commit(client, import_id, tickers=["GOOG"])

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert _held(client, account_url) == {}


def test_the_same_file_is_refused_a_second_time(client: httpx.Client, account_url: str) -> None:
    import_id = _preview(client, account_url, "generic-average-price.csv").json()["import_id"]
    _commit(client, import_id)

    again = _preview(client, account_url, "generic-average-price.csv")

    assert again.status_code == 409


def test_a_preview_cannot_be_committed_twice(client: httpx.Client, account_url: str) -> None:
    import_id = _preview(client, account_url, "generic-average-price.csv").json()["import_id"]
    _commit(client, import_id)

    assert _commit(client, import_id).status_code == 404


def test_a_trades_file_is_replayed_into_positions(client: httpx.Client, account_url: str) -> None:
    response = _preview(client, account_url, "generic-trades.csv")

    assert response.status_code == 200
    body = response.json()
    assert (body["source"], body["kind"]) == ("trades", "trades")
    assert len(body["trades"]) == 8
    assert body["duplicates"] == []
    positions = {p["ticker"]: (p["quantity"], p["average_price"]) for p in body["positions"]}
    _assert_position(positions["AAPL"], 9, 145.685)
    _assert_position(positions["VOD.L"], 600, 0.699)
    _assert_position(positions["MSFT"], 4, 319.9875)
    _assert_position(positions["AMZN"], 3, 316.04)
    assert {t["currency"] for t in body["trades"] if t["ticker"] == "VOD.L"} == {"GBp"}


def test_bad_trade_rows_and_an_oversized_sell_are_reported(
    client: httpx.Client, account_url: str
) -> None:
    body = _preview(client, account_url, "generic-trades.csv").json()

    reasons = {row["ticker"]: row["reason"] for row in body["invalid_rows"]}
    assert reasons.keys() == {"MSFT", "TSLA", "NVDA"}
    assert "sells 10 but only 4 held on 2024-03-01" in reasons["MSFT"]
    assert "not a number" in reasons["TSLA"]
    assert "not YYYY-MM-DD" in reasons["NVDA"]


def test_committing_trades_records_the_valid_ones(client: httpx.Client, account_url: str) -> None:
    import_id = _preview(client, account_url, "generic-trades.csv").json()["import_id"]

    response = _commit(client, import_id)

    assert response.status_code == 200
    body = response.json()
    assert (body["trades_added"], body["duplicates_skipped"]) == (8, 0)
    assert [row["ticker"] for row in body["rejected"]] == ["MSFT"]
    held = _held(client, account_url)
    _assert_position(held["AAPL"], 9, 145.685)
    _assert_position(held["VOD.L"], 600, 0.699)
    _assert_position(held["MSFT"], 4, 319.9875)
    assert "TSLA" not in held
    assert "NVDA" not in held


def test_an_unknown_source_is_unprocessable(client: httpx.Client, account_url: str) -> None:
    response = _preview(client, account_url, "generic-trades.csv", source="bogus")

    assert response.status_code == 422


def test_an_unknown_account_is_not_found(client: httpx.Client) -> None:
    response = client.post(
        "/api/v1/users/me/accounts/999999/imports",
        json={"source": "auto", "content": _csv("generic-trades.csv")},
    )

    assert response.status_code == 404
