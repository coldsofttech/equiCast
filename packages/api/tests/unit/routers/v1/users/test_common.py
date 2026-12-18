"""The user helpers."""

import base64

import pytest
from equicast import User

from equicast_api._routers._v1._users._common import decode_picture, picture_data_url, user_response

PNG = b"\x89PNG\r\n"
PNG_URL = "data:image/png;base64," + base64.b64encode(PNG).decode()


# --- helpers ------------------------------------------------------------------------------------


def test_no_picture_gives_no_data_url() -> None:
    assert picture_data_url(None, None) is None
    assert picture_data_url(None, "image/png") is None


def test_a_picture_becomes_a_base64_data_url() -> None:
    assert picture_data_url(PNG, "image/png") == PNG_URL


def test_user_response_copies_every_field() -> None:
    user = User(
        7,
        "alice",
        "Alice",
        "Smith",
        PNG,
        "image/png",
        "USD",
        "per_transaction",
        "UK",
        "higher",
        7,
        15,
        "1Y",
        "yahoo_finance",
    )
    body = user_response(user).model_dump()
    assert body == {
        "id": 7,
        "username": "alice",
        "first_name": "Alice",
        "last_name": "Smith",
        "picture": PNG_URL,
        "currency": "USD",
        "transaction_type": "per_transaction",
        "tax_residency": "UK",
        "income_tax_band": "higher",
        "news_days": 7,
        "market_provider": "yahoo_finance",
        "live_refresh_minutes": 15,
        "default_period": "1Y",
        "screener_show_all": False,
        "risk_view": "single",
        "page_size": 10,
        "holding_card_style": "normal",
        "dashboard_accounts_sort": "value",
        "dashboard_goals_sort": "order",
    }


def test_user_response_never_includes_credentials() -> None:
    assert not {"salt", "password_hash", "password"} & set(user_response(User(1, "a")).model_dump())


def test_decoding_nothing() -> None:
    assert decode_picture(None) == (None, None)


def test_decoding_a_data_url() -> None:
    assert decode_picture(PNG_URL) == (PNG, "image/png")


@pytest.mark.parametrize(
    "bad",
    ["", "image/png;base64,AAAA", "data:image/png,AAAA", "plain text"],
)
def test_a_malformed_data_url_is_refused(bad: str) -> None:
    with pytest.raises(ValueError, match="base64 data URL"):
        decode_picture(bad)


def test_invalid_base64_is_refused() -> None:
    with pytest.raises(ValueError, match="not valid base64"):
        decode_picture("data:image/png;base64,@@@@")
