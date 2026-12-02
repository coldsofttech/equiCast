import dataclasses
from pathlib import Path

import pytest

from equicast import accounts
from equicast.accounts import AccountStore
from equicast.accounts.mapping import account_from_row as _account
from equicast.accounts.validation import validate as _validate
from equicast.config import catalog
from equicast.config.choices import ACCOUNT_TYPE_CODES
from equicast.errors import (
    AccountExistsError,
    UnknownAccountError,
    UnknownUserError,
    ValidationError,
)
from equicast.holdings import HoldingStore
from equicast.models import Account
from equicast.pies import PieStore
from equicast.security import passwords as password_module
from equicast.users import UserStore

_LIMITS = catalog.section("account_limits", catalog.ACCOUNTS)
MAX_NAME_LENGTH = _LIMITS["name"]
MAX_DESCRIPTION_LENGTH = _LIMITS["description"]
MAX_VENDOR_LENGTH = _LIMITS["vendor"]
MAX_ICON_LENGTH = _LIMITS["icon"]


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    """Two users sharing one database file."""

    def __init__(self, path: Path) -> None:
        users = UserStore(path)
        self.alice = users.register("alice", "correct horse").id
        self.bob = users.register("bob", "correct horse").id
        self.path = path
        self.accounts = AccountStore(path)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "accounts.db")


# --- configuration ------------------------------------------------------------------------------


def test_limits_come_from_the_configuration() -> None:
    assert (MAX_NAME_LENGTH, MAX_DESCRIPTION_LENGTH, MAX_VENDOR_LENGTH, MAX_ICON_LENGTH) == (
        100,
        500,
        100,
        100,
    )


def test_the_supported_account_types() -> None:
    assert ACCOUNT_TYPE_CODES == ("ISA", "GIA", "SIPP", "LISA", "JISA")


# --- _account -----------------------------------------------------------------------------------


def test_account_copies_a_row(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA", "desc", "Vendor", "bank")
    row = world.accounts._accounts.for_user(world.alice)[0]
    assert _account(row) == created
    assert created == Account(created.id, world.alice, "My ISA", "ISA", "desc", "Vendor", "bank")


# --- _validate ----------------------------------------------------------------------------------


def test_validate_strips_every_value() -> None:
    assert _validate("  My ISA ", "ISA", " desc ", " Vendor ", " bank ") == (
        "My ISA",
        "desc",
        "Vendor",
        "bank",
    )


@pytest.mark.parametrize("icon", [None, "", "   "])
def test_validate_turns_a_blank_icon_into_none(icon: str | None) -> None:
    assert _validate("My ISA", "ISA", "", "", icon)[3] is None


@pytest.mark.parametrize("name", ["", "   ", "\t\n"])
def test_validate_refuses_an_empty_name(name: str) -> None:
    with pytest.raises(ValidationError, match="name must not be empty"):
        _validate(name, "ISA", "", "", None)


@pytest.mark.parametrize("account_type", ["", "isa", "ISA ", "STOCKS", "ISAS"])
def test_validate_refuses_an_unknown_type(account_type: str) -> None:
    with pytest.raises(ValidationError, match="account type must be one of: ISA, GIA, SIPP"):
        _validate("My ISA", account_type, "", "", None)


@pytest.mark.parametrize("account_type", ACCOUNT_TYPE_CODES)
def test_validate_accepts_every_supported_type(account_type: str) -> None:
    _validate("Name", account_type, "", "", None)


@pytest.mark.parametrize(
    ("args", "label", "limit"),
    [
        (("n" * (MAX_NAME_LENGTH + 1), "ISA", "", "", None), "name", MAX_NAME_LENGTH),
        (
            ("Name", "ISA", "d" * (MAX_DESCRIPTION_LENGTH + 1), "", None),
            "description",
            MAX_DESCRIPTION_LENGTH,
        ),
        (("Name", "ISA", "", "v" * (MAX_VENDOR_LENGTH + 1), None), "vendor", MAX_VENDOR_LENGTH),
        (("Name", "ISA", "", "", "i" * (MAX_ICON_LENGTH + 1)), "icon", MAX_ICON_LENGTH),
    ],
)
def test_validate_refuses_a_value_one_character_too_long(
    args: tuple[str, str, str, str, str | None], label: str, limit: int
) -> None:
    with pytest.raises(ValidationError, match=f"{label} must be at most {limit} characters"):
        _validate(*args)


def test_validate_accepts_values_of_exactly_the_limit() -> None:
    values = ("n" * 100, "ISA", "d" * 500, "v" * 100, "i" * 100)
    assert _validate(*values) == ("n" * 100, "d" * 500, "v" * 100, "i" * 100)


def test_validate_counts_the_stripped_length() -> None:
    assert _validate(" " + "n" * 100 + " ", "ISA", "", "", None)[0] == "n" * 100


def test_validate_checks_the_name_then_the_type() -> None:
    with pytest.raises(ValidationError, match="name must not be empty"):
        _validate("", "nope", "", "", None)


# --- create -------------------------------------------------------------------------------------


def test_create_returns_the_new_account(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    assert created == Account(created.id, world.alice, "My ISA", "ISA", "", "", None)
    assert isinstance(created.id, int)


def test_create_stores_every_detail(world: World) -> None:
    created = world.accounts.create(world.alice, " My ISA ", "LISA", " d ", " Vendor ", " bank ")
    assert (created.name, created.description, created.vendor, created.icon) == (
        "My ISA",
        "d",
        "Vendor",
        "bank",
    )
    assert created.account_type == "LISA"


def test_create_gives_each_account_its_own_id(world: World) -> None:
    first = world.accounts.create(world.alice, "One", "ISA")
    second = world.accounts.create(world.alice, "Two", "ISA")
    assert first.id != second.id


def test_create_refuses_bad_details_and_stores_nothing(world: World) -> None:
    for name, account_type in (("", "ISA"), ("Name", "nope")):
        with pytest.raises(ValidationError):
            world.accounts.create(world.alice, name, account_type)
    assert world.accounts.for_user(world.alice) == []


def test_create_for_an_unknown_user(world: World) -> None:
    with pytest.raises(UnknownUserError, match="user not found"):
        world.accounts.create(9999, "My ISA", "ISA")


def test_create_checks_the_details_before_the_user(world: World) -> None:
    with pytest.raises(ValidationError):
        world.accounts.create(9999, "", "ISA")


def test_create_refuses_a_duplicate_name(world: World) -> None:
    world.accounts.create(world.alice, "My ISA", "ISA")
    with pytest.raises(AccountExistsError, match="already have an account"):
        world.accounts.create(world.alice, "My ISA", "GIA")
    assert len(world.accounts.for_user(world.alice)) == 1


def test_create_finds_a_duplicate_after_stripping(world: World) -> None:
    world.accounts.create(world.alice, "My ISA", "ISA")
    with pytest.raises(AccountExistsError):
        world.accounts.create(world.alice, "  My ISA ", "ISA")


def test_the_same_name_may_be_used_by_another_user(world: World) -> None:
    world.accounts.create(world.alice, "My ISA", "ISA")
    assert world.accounts.create(world.bob, "My ISA", "ISA").user_id == world.bob


# --- for_user and get ---------------------------------------------------------------------------


def test_a_user_starts_without_accounts(world: World) -> None:
    assert world.accounts.for_user(world.alice) == []


def test_accounts_are_listed_oldest_first(world: World) -> None:
    for name in ("Zeta", "Alpha", "Mid"):
        world.accounts.create(world.alice, name, "ISA")
    assert [a.name for a in world.accounts.for_user(world.alice)] == ["Zeta", "Alpha", "Mid"]


def test_each_user_lists_only_their_own_accounts(world: World) -> None:
    world.accounts.create(world.alice, "Alice ISA", "ISA")
    world.accounts.create(world.bob, "Bob ISA", "ISA")
    assert [a.name for a in world.accounts.for_user(world.alice)] == ["Alice ISA"]
    assert [a.name for a in world.accounts.for_user(world.bob)] == ["Bob ISA"]


def test_an_unknown_user_has_no_accounts(world: World) -> None:
    assert world.accounts.for_user(9999) == []


def test_get_returns_the_account(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    assert world.accounts.get(world.alice, created.id) == created


def test_get_an_unknown_account(world: World) -> None:
    with pytest.raises(UnknownAccountError, match="account not found"):
        world.accounts.get(world.alice, 9999)


def test_get_another_users_account(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    with pytest.raises(UnknownAccountError):
        world.accounts.get(world.bob, created.id)


# --- update -------------------------------------------------------------------------------------


def test_update_changes_every_detail(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA", "old", "Old vendor", "old")
    updated = world.accounts.update(
        world.alice, created.id, " New name ", "GIA", " new ", " New vendor ", " bank "
    )
    assert updated == Account(
        created.id, world.alice, "New name", "GIA", "new", "New vendor", "bank"
    )
    assert world.accounts.get(world.alice, created.id) == updated


def test_update_clears_optional_details(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA", "d", "v", "bank")
    updated = world.accounts.update(world.alice, created.id, "My ISA", "ISA")
    assert (updated.description, updated.vendor, updated.icon) == ("", "", None)


def test_update_keeps_the_id_and_owner(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    updated = world.accounts.update(world.alice, created.id, "Other", "GIA")
    assert (updated.id, updated.user_id) == (created.id, world.alice)


def test_update_with_its_own_name_is_allowed(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    assert world.accounts.update(world.alice, created.id, "My ISA", "GIA").account_type == "GIA"


def test_update_refuses_a_name_taken_by_another_account(world: World) -> None:
    world.accounts.create(world.alice, "One", "ISA")
    second = world.accounts.create(world.alice, "Two", "ISA")
    with pytest.raises(AccountExistsError):
        world.accounts.update(world.alice, second.id, "One", "ISA")
    assert world.accounts.get(world.alice, second.id).name == "Two"


def test_update_allows_a_name_used_by_another_user(world: World) -> None:
    world.accounts.create(world.bob, "Shared", "ISA")
    mine = world.accounts.create(world.alice, "Mine", "ISA")
    assert world.accounts.update(world.alice, mine.id, "Shared", "ISA").name == "Shared"


def test_update_refuses_bad_details_and_changes_nothing(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    for name, account_type in (("", "ISA"), ("New", "nope")):
        with pytest.raises(ValidationError):
            world.accounts.update(world.alice, created.id, name, account_type)
    assert world.accounts.get(world.alice, created.id) == created


def test_update_an_unknown_account(world: World) -> None:
    with pytest.raises(UnknownAccountError):
        world.accounts.update(world.alice, 9999, "Name", "ISA")


def test_update_another_users_account(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    with pytest.raises(UnknownAccountError):
        world.accounts.update(world.bob, created.id, "Hijacked", "ISA")
    assert world.accounts.get(world.alice, created.id).name == "My ISA"


# --- delete -------------------------------------------------------------------------------------


def test_delete_removes_the_account(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    world.accounts.delete(world.alice, created.id)
    assert world.accounts.for_user(world.alice) == []
    with pytest.raises(UnknownAccountError):
        world.accounts.get(world.alice, created.id)


def test_delete_leaves_the_other_accounts(world: World) -> None:
    keep = world.accounts.create(world.alice, "Keep", "ISA")
    gone = world.accounts.create(world.alice, "Gone", "ISA")
    world.accounts.delete(world.alice, gone.id)
    assert world.accounts.for_user(world.alice) == [keep]


def test_delete_an_unknown_account(world: World) -> None:
    with pytest.raises(UnknownAccountError):
        world.accounts.delete(world.alice, 9999)


def test_delete_another_users_account(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    with pytest.raises(UnknownAccountError):
        world.accounts.delete(world.bob, created.id)
    assert world.accounts.get(world.alice, created.id) == created


def test_deleting_twice_fails_the_second_time(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    world.accounts.delete(world.alice, created.id)
    with pytest.raises(UnknownAccountError):
        world.accounts.delete(world.alice, created.id)


def test_delete_removes_the_holdings_and_pies_of_the_account(world: World) -> None:
    gone = world.accounts.create(world.alice, "Gone", "ISA")
    keep = world.accounts.create(world.alice, "Keep", "ISA")
    holdings, pies = HoldingStore(world.path), PieStore(world.path)
    for account in (gone, keep):
        holdings.add(world.alice, account.id, "AAPL")
        pies.add(world.alice, account.id, "Tech")
    world.accounts.delete(world.alice, gone.id)
    assert holdings._holdings.for_account(gone.id) == []
    assert pies._pies.for_account(gone.id) == []
    assert len(holdings.for_account(world.alice, keep.id)) == 1
    assert len(pies.for_account(world.alice, keep.id)) == 1


def test_a_deleted_name_can_be_used_again(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    world.accounts.delete(world.alice, created.id)
    assert world.accounts.create(world.alice, "My ISA", "GIA").account_type == "GIA"


# --- persistence --------------------------------------------------------------------------------


def test_accounts_are_kept_in_the_database_file(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA", "d", "v", "bank")
    assert AccountStore(world.path).get(world.alice, created.id) == created


def test_the_store_creates_its_database(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "accounts.db"
    AccountStore(path)
    assert path.is_file()


def test_accounts_are_immutable(world: World) -> None:
    created = world.accounts.create(world.alice, "My ISA", "ISA")
    with pytest.raises(dataclasses.FrozenInstanceError):
        created.name = "Other"  # type: ignore[misc]


def test_module_exposes_the_store() -> None:
    assert accounts.AccountStore is AccountStore
