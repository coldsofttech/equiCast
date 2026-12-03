from equicast.config.choices import (
    ACCOUNT_TYPES,
    CURRENCIES,
    INCOME_TAX_BANDS,
    NEWS_DAYS,
    PRICE_PERIODS,
    TAX_RESIDENCIES,
    TRANSACTION_TYPES,
)
from fastapi.testclient import TestClient

URL = "/api/v1/settings/options"


def test_every_list_of_choices_is_returned(client: TestClient) -> None:
    body = client.get(URL).json()
    assert set(body) == {
        "currencies",
        "transaction_types",
        "tax_residencies",
        "income_tax_bands",
        "news_days",
        "price_periods",
        "account_types",
    }


def test_currencies_carry_a_code_name_and_symbol(client: TestClient) -> None:
    body = client.get(URL).json()["currencies"]
    assert body[0] == {"code": "GBP", "name": "British pound", "symbol": "£"}
    assert [c["code"] for c in body] == [c.code for c in CURRENCIES]


def test_choices_follow_the_catalogue_order(client: TestClient) -> None:
    body = client.get(URL).json()
    assert [c["code"] for c in body["transaction_types"]] == [c.code for c in TRANSACTION_TYPES]
    assert [c["code"] for c in body["tax_residencies"]] == [c.code for c in TAX_RESIDENCIES]
    assert [c["code"] for c in body["price_periods"]] == [c.code for c in PRICE_PERIODS]
    assert [c["code"] for c in body["account_types"]] == [c.code for c in ACCOUNT_TYPES]


def test_income_tax_bands_carry_their_rate(client: TestClient) -> None:
    bands = client.get(URL).json()["income_tax_bands"]
    assert [(b["code"], b["rate"]) for b in bands] == [(b.code, b.rate) for b in INCOME_TAX_BANDS]
    assert [b["rate"] for b in bands] == [20, 40, 45]


def test_news_windows_carry_their_days(client: TestClient) -> None:
    windows = client.get(URL).json()["news_days"]
    assert [w["days"] for w in windows] == [w.days for w in NEWS_DAYS]
    assert windows[0] == {"days": 7, "name": "Last 7 days"}


def test_the_choices_match_what_the_settings_update_accepts(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    user = make_user()
    body = client.get(URL).json()
    for currency in body["currencies"]:
        payload = {
            "currency": currency["code"],
            "transaction_type": body["transaction_types"][0]["code"],
            "tax_residency": body["tax_residencies"][0]["code"],
            "income_tax_band": body["income_tax_bands"][0]["code"],
        }
        assert client.put(f"/api/v1/users/{user.id}/settings", json=payload).status_code == 200


def test_the_choices_do_not_change_between_calls(client: TestClient) -> None:
    assert client.get(URL).json() == client.get(URL).json()


def test_only_get_is_allowed(client: TestClient) -> None:
    assert client.post(URL).status_code == 405
