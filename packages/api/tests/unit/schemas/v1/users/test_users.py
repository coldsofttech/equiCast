import pytest
from pydantic import ValidationError

from equicast_api.schemas.v1 import (
    AccountDelete,
    PasswordChange,
    ProfileUpdate,
    RecoveryStatusResponse,
    RecoveryUpdate,
    SettingsUpdate,
    UserResponse,
)

SETTINGS = {
    "currency": "USD",
    "transaction_type": "per_transaction",
    "tax_residency": "UK",
    "income_tax_band": "higher",
}
CHOICES = [{"question": i, "answer": "a"} for i in (0, 1, 2)]


def test_a_user_response_has_the_defaults_of_a_new_account() -> None:
    assert UserResponse(id=1, username="ada").model_dump() == {
        "id": 1,
        "username": "ada",
        "first_name": "",
        "last_name": "",
        "picture": None,
        "currency": "GBP",
        "transaction_type": "average_cost",
        "tax_residency": "UK",
        "income_tax_band": "basic",
        "news_days": 30,
        "market_provider": "yahoo_finance",
        "live_refresh_minutes": 5,
        "default_period": "MAX",
    }


def test_a_user_response_holds_no_credentials() -> None:
    assert not {"password", "salt", "password_hash"} & set(UserResponse.model_fields)


# --- profile ------------------------------------------------------------------------------------


def test_a_profile_needs_only_a_username() -> None:
    body = ProfileUpdate(username="ada")
    assert (body.first_name, body.last_name, body.picture) == ("", "", None)


@pytest.mark.parametrize(
    ("field", "limit"),
    [("username", 100), ("first_name", 100), ("last_name", 100), ("picture", 1_500_000)],
)
def test_a_profile_is_limited(field: str, limit: int) -> None:
    ProfileUpdate(**{"username": "u", field: "x" * limit})
    with pytest.raises(ValidationError):
        ProfileUpdate(**{"username": "u", field: "x" * (limit + 1)})


def test_a_profile_without_a_username_is_refused() -> None:
    with pytest.raises(ValidationError):
        ProfileUpdate()  # type: ignore[call-arg]


# --- settings -----------------------------------------------------------------------------------


def test_settings_have_defaults_for_the_market_part() -> None:
    body = SettingsUpdate(**SETTINGS)  # type: ignore[arg-type]
    assert (
        body.news_days,
        body.market_provider,
        body.live_refresh_minutes,
        body.default_period,
    ) == (
        30,
        "yahoo_finance",
        5,
        "MAX",
    )


@pytest.mark.parametrize("field", list(SETTINGS))
def test_the_general_settings_are_required(field: str) -> None:
    data = {k: v for k, v in SETTINGS.items() if k != field}
    with pytest.raises(ValidationError):
        SettingsUpdate(**data)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("field", "good", "bad"),
    [
        ("currency", ["GBP", "USD", "EUR", "INR"], ["JPY", "gbp", ""]),
        ("transaction_type", ["average_cost", "per_transaction"], ["fifo", "Average_Cost"]),
        ("tax_residency", ["UK"], ["US", "uk"]),
        ("income_tax_band", ["basic", "higher", "additional"], ["super", "BASIC"]),
        ("news_days", [7, 14, 30, 60, 90], [0, 1, 8, 365]),
        ("market_provider", ["yahoo_finance"], ["bloomberg", ""]),
        (
            "default_period",
            ["1D", "1W", "1M", "3M", "6M", "YTD", "1Y", "2Y", "3Y", "5Y", "10Y", "MAX"],
            ["5D", "max", ""],
        ),
    ],
)
def test_each_choice_accepts_only_its_values(
    field: str, good: list[object], bad: list[object]
) -> None:
    for value in good:
        SettingsUpdate(**{**SETTINGS, field: value})  # type: ignore[arg-type]
    for value in bad:
        with pytest.raises(ValidationError):
            SettingsUpdate(**{**SETTINGS, field: value})  # type: ignore[arg-type]


@pytest.mark.parametrize("minutes", [1, 30, 60])
def test_a_refresh_rate_inside_the_range(minutes: int) -> None:
    assert SettingsUpdate(**SETTINGS, live_refresh_minutes=minutes).live_refresh_minutes == minutes  # type: ignore[arg-type]


@pytest.mark.parametrize("minutes", [0, -1, 61])
def test_a_refresh_rate_outside_the_range(minutes: int) -> None:
    with pytest.raises(ValidationError):
        SettingsUpdate(**SETTINGS, live_refresh_minutes=minutes)  # type: ignore[arg-type]


def test_the_choices_match_the_library_catalogue() -> None:
    from typing import get_args

    from equicast.settings import (
        CURRENCY_CODES,
        INCOME_TAX_BAND_CODES,
        NEWS_DAY_VALUES,
        PRICE_PERIOD_CODES,
        TAX_RESIDENCY_CODES,
        TRANSACTION_TYPE_CODES,
    )

    fields = SettingsUpdate.model_fields
    assert set(get_args(fields["currency"].annotation)) == set(CURRENCY_CODES)
    assert set(get_args(fields["transaction_type"].annotation)) == set(TRANSACTION_TYPE_CODES)
    assert set(get_args(fields["tax_residency"].annotation)) == set(TAX_RESIDENCY_CODES)
    assert set(get_args(fields["income_tax_band"].annotation)) == set(INCOME_TAX_BAND_CODES)
    assert set(get_args(fields["news_days"].annotation)) == set(NEWS_DAY_VALUES)
    assert set(get_args(fields["default_period"].annotation)) == set(PRICE_PERIOD_CODES)


# --- password, recovery and deleting ------------------------------------------------------------


def test_a_password_change_needs_both_passwords_within_the_limit() -> None:
    PasswordChange(current_password="c" * 200, new_password="n" * 200)
    for data in (
        {"current_password": "c" * 201, "new_password": "n"},
        {"current_password": "c", "new_password": "n" * 201},
        {"current_password": "c"},
        {},
    ):
        with pytest.raises(ValidationError):
            PasswordChange(**data)


def test_a_recovery_update_needs_exactly_three_choices() -> None:
    assert len(RecoveryUpdate(recovery=CHOICES).recovery) == 3  # type: ignore[arg-type]
    for count in (0, 2, 4):
        with pytest.raises(ValidationError):
            RecoveryUpdate(recovery=[CHOICES[0]] * count)  # type: ignore[arg-type]


def test_the_recovery_status_is_a_list_of_positions() -> None:
    assert RecoveryStatusResponse(questions=[0, 1, 2]).questions == [0, 1, 2]
    assert RecoveryStatusResponse(questions=[]).questions == []
    with pytest.raises(ValidationError):
        RecoveryStatusResponse(questions=["x"])  # type: ignore[list-item]


def test_deleting_needs_a_password_within_the_limit() -> None:
    AccountDelete(password="p" * 200)
    with pytest.raises(ValidationError):
        AccountDelete(password="p" * 201)
    with pytest.raises(ValidationError):
        AccountDelete()  # type: ignore[call-arg]
