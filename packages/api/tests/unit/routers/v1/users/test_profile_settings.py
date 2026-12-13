"""A user's settings."""

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import EquiCast
    from fastapi.testclient import TestClient


def url(user_id: int, tail: str = "") -> str:
    return f"/api/v1/users/me{tail}"


# --- settings -----------------------------------------------------------------------------------

SETTINGS = {
    "currency": "USD",
    "transaction_type": "per_transaction",
    "tax_residency": "UK",
    "income_tax_band": "higher",
    "news_days": 7,
    "market_provider": "yahoo_finance",
    "live_refresh_minutes": 15,
    "default_period": "1Y",
}


def test_settings_can_be_updated(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    response = client.put(url(user.id, "/settings"), json=SETTINGS)
    assert response.status_code == 200
    body = response.json()
    assert {key: body[key] for key in SETTINGS} == SETTINGS


def test_the_transaction_type_cannot_change_while_shares_are_held(
    client: TestClient, make_user: Callable[..., Any], equicast: EquiCast
) -> None:
    user = make_user()
    session = equicast.login("alice", "correct horse")
    account = session.accounts.create("ISA", "ISA")
    session.holdings.add(account.id, "AAPL", quantity=2, average_price=10)

    response = client.put(url(user.id, "/settings"), json=SETTINGS)

    assert response.status_code == 422
    assert "transaction type cannot be changed" in response.json()["detail"]
    same_type = {**SETTINGS, "transaction_type": "average_cost"}
    assert client.put(url(user.id, "/settings"), json=same_type).status_code == 200


def test_settings_have_defaults_for_the_market_part(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    minimal = {
        k: SETTINGS[k] for k in ("currency", "transaction_type", "tax_residency", "income_tax_band")
    }
    body = client.put(url(user.id, "/settings"), json=minimal).json()
    assert (body["news_days"], body["live_refresh_minutes"], body["default_period"]) == (
        30,
        5,
        "MAX",
    )


def test_the_screener_choice_is_kept_unless_it_is_sent(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    shown = client.put(url(user.id, "/settings"), json={**SETTINGS, "screener_show_all": True})
    assert shown.json()["screener_show_all"] is True
    kept = client.put(url(user.id, "/settings"), json=SETTINGS)
    assert kept.json()["screener_show_all"] is True
    hidden = client.put(url(user.id, "/settings"), json={**SETTINGS, "screener_show_all": False})
    assert hidden.json()["screener_show_all"] is False


def test_the_risk_view_is_kept_unless_it_is_sent(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    chosen = client.put(url(user.id, "/settings"), json={**SETTINGS, "risk_view": "composition"})
    assert chosen.json()["risk_view"] == "composition"
    kept = client.put(url(user.id, "/settings"), json=SETTINGS)
    assert kept.json()["risk_view"] == "composition"
    wrong = client.put(url(user.id, "/settings"), json={**SETTINGS, "risk_view": "other"})
    assert wrong.status_code == 422


def test_settings_are_stored(
    client: TestClient, make_user: Callable[..., Any], equicast: EquiCast
) -> None:
    user = make_user()
    client.put(url(user.id, "/settings"), json=SETTINGS)
    assert equicast.login("alice", "correct horse").user.currency == "USD"


def test_settings_of_an_signed_out_are_401(client: TestClient) -> None:
    assert client.put(url(999, "/settings"), json=SETTINGS).status_code == 401


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("currency", "JPY"),
        ("transaction_type", "fifo"),
        ("tax_residency", "US"),
        ("income_tax_band", "super"),
        ("news_days", 5),
        ("market_provider", "bloomberg"),
        ("live_refresh_minutes", 0),
        ("live_refresh_minutes", 61),
        ("default_period", "5D"),
    ],
)
def test_an_unsupported_choice_is_422(
    client: TestClient, make_user: Callable[..., Any], field: str, value: object
) -> None:
    user = make_user()
    assert client.put(url(user.id, "/settings"), json={**SETTINGS, field: value}).status_code == 422


def test_a_settings_value_the_store_refuses_is_422(
    client: TestClient,
    make_user: Callable[..., Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*args: object) -> None:
        raise ValueError("not a supported choice")

    from equicast._client._profile import Profile

    monkeypatch.setattr(Profile, "update_settings", refuse)
    user = make_user()
    response = client.put(url(user.id, "/settings"), json=SETTINGS)
    assert response.status_code == 422
    assert "not a supported choice" in response.text
