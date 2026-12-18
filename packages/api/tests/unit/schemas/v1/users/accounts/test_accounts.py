import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import AccountCreate, AccountResponse


def test_an_account_needs_a_name_and_a_type() -> None:
    body = AccountCreate(name="My ISA", account_type="ISA")
    assert body.model_dump() == {
        "name": "My ISA",
        "description": "",
        "account_type": "ISA",
        "vendor": "",
        "icon": None,
    }


@pytest.mark.parametrize("data", [{}, {"name": "x"}, {"account_type": "ISA"}])
def test_the_name_and_the_type_are_required(data: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        AccountCreate(**data)


@pytest.mark.parametrize(
    ("field", "limit"),
    [("name", 100), ("description", 500), ("account_type", 20), ("vendor", 100), ("icon", 100)],
)
def test_each_text_is_limited(field: str, limit: int) -> None:
    base = {"name": "n", "account_type": "ISA"}
    AccountCreate(**{**base, field: "x" * limit})
    with pytest.raises(ValidationError):
        AccountCreate(**{**base, field: "x" * (limit + 1)})


def test_the_account_type_is_not_checked_here() -> None:
    assert AccountCreate(name="n", account_type="whatever").account_type == "whatever"


def test_an_account_response() -> None:
    assert AccountResponse(id=1, name="My ISA", account_type="ISA").model_dump() == {
        "id": 1,
        "name": "My ISA",
        "description": "",
        "account_type": "ISA",
        "vendor": "",
        "icon": None,
        "value": 0,
        "cost": 0,
        "profit": 0,
        "profit_pct": 0,
        "unpriced_count": 0,
        "holdings_count": 0,
        "pies_count": 0,
        "today_change": None,
        "today_pct": None,
    }


def test_an_account_response_needs_an_id_a_name_and_a_type() -> None:
    for data in (
        {"name": "n", "account_type": "ISA"},
        {"id": 1, "account_type": "ISA"},
        {"id": 1, "name": "n"},
    ):
        with pytest.raises(ValidationError):
            AccountResponse(**data)
