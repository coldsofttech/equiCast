from __future__ import annotations

import dataclasses

import pytest

from equicast import models
from equicast.models import Account


def test_required_fields_and_defaults() -> None:
    account = Account(1, 2, "My ISA", "ISA")
    assert (account.id, account.user_id, account.name, account.account_type) == (
        1,
        2,
        "My ISA",
        "ISA",
    )
    assert (account.description, account.vendor, account.icon) == ("", "", None)


def test_every_field_can_be_set() -> None:
    account = Account(1, 2, "My ISA", "ISA", "desc", "Vendor", "bank")
    assert (account.description, account.vendor, account.icon) == ("desc", "Vendor", "bank")


def test_positional_field_order() -> None:
    assert [f.name for f in dataclasses.fields(Account)] == [
        "id",
        "user_id",
        "name",
        "account_type",
        "description",
        "vendor",
        "icon",
    ]


@pytest.mark.parametrize("missing", [(), (1,), (1, 2), (1, 2, "n")])
def test_the_first_four_fields_are_required(missing: tuple[object, ...]) -> None:
    with pytest.raises(TypeError):
        Account(*missing)  # type: ignore[arg-type]


def test_it_is_frozen() -> None:
    account = Account(1, 2, "My ISA", "ISA")
    with pytest.raises(dataclasses.FrozenInstanceError):
        account.name = "Other"  # type: ignore[misc]


def test_equal_accounts_are_equal_and_hash_alike() -> None:
    assert Account(1, 2, "n", "ISA") == Account(1, 2, "n", "ISA")
    assert hash(Account(1, 2, "n", "ISA")) == hash(Account(1, 2, "n", "ISA"))
    assert Account(1, 2, "n", "ISA") != Account(1, 2, "n", "GIA")


def test_replace_makes_a_changed_copy() -> None:
    account = Account(1, 2, "n", "ISA")
    assert dataclasses.replace(account, name="m") == Account(1, 2, "m", "ISA")
    assert account.name == "n"


def test_it_is_exported_from_the_package() -> None:
    assert models.Account is Account
    assert "Account" in models.__all__
