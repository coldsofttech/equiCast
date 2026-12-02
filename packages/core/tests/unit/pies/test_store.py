from pathlib import Path

import pytest

from equicast import pies
from equicast.accounts import AccountStore
from equicast.config import catalog
from equicast.errors import PieExistsError, UnknownAccountError, ValidationError
from equicast.models import Pie
from equicast.pies import PieStore
from equicast.pies.mapping import pie_from_row as _pie
from equicast.pies.validation import validate as _validate
from equicast.security import passwords as password_module
from equicast.users import UserStore

_LIMITS = catalog.section("pie_limits", catalog.PIES)
MAX_NAME_LENGTH = _LIMITS["name"]
MAX_DESCRIPTION_LENGTH = _LIMITS["description"]
MAX_ICON_LENGTH = _LIMITS["icon"]


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class World:
    """Two users, each with an account, sharing one database file."""

    def __init__(self, path: Path) -> None:
        users = UserStore(path)
        self.alice = users.register("alice", "correct horse").id
        self.bob = users.register("bob", "correct horse").id
        accounts = AccountStore(path)
        self.alice_isa = accounts.create(self.alice, "My ISA", "ISA").id
        self.alice_lisa = accounts.create(self.alice, "My LISA", "LISA").id
        self.bob_isa = accounts.create(self.bob, "Bob ISA", "ISA").id
        self.accounts = accounts
        self.pies = PieStore(path)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "pies.db")


# --- limits -------------------------------------------------------------------------------------


def test_limits_come_from_the_configuration() -> None:
    assert (MAX_NAME_LENGTH, MAX_DESCRIPTION_LENGTH, MAX_ICON_LENGTH) == (100, 500, 100)


# --- _pie ---------------------------------------------------------------------------------------


def test_pie_copies_a_row(world: World) -> None:
    created = world.pies.add(world.alice, world.alice_isa, "Tech", "Big tech", "rocket")
    row = world.pies._pies.for_account(world.alice_isa)[0]
    assert _pie(row) == created == Pie(row.id, world.alice_isa, "Tech", "Big tech", "rocket")


# --- _validate ----------------------------------------------------------------------------------


def test_validate_strips_every_value() -> None:
    assert _validate("  Tech ", "  Big tech  ", "  rocket ") == ("Tech", "Big tech", "rocket")


@pytest.mark.parametrize("icon", [None, "", "   "])
def test_validate_turns_a_blank_icon_into_none(icon: str | None) -> None:
    assert _validate("Tech", "", icon) == ("Tech", "", None)


@pytest.mark.parametrize("name", ["", "   ", "\t\n"])
def test_validate_refuses_an_empty_name(name: str) -> None:
    with pytest.raises(ValidationError, match="name must not be empty"):
        _validate(name, "", None)


@pytest.mark.parametrize(
    ("args", "label", "limit"),
    [
        (("n" * (MAX_NAME_LENGTH + 1), "", None), "name", MAX_NAME_LENGTH),
        (("Tech", "d" * (MAX_DESCRIPTION_LENGTH + 1), None), "description", MAX_DESCRIPTION_LENGTH),
        (("Tech", "", "i" * (MAX_ICON_LENGTH + 1)), "icon", MAX_ICON_LENGTH),
    ],
)
def test_validate_refuses_a_value_one_character_too_long(
    args: tuple[str, str, str | None], label: str, limit: int
) -> None:
    with pytest.raises(ValidationError, match=f"{label} must be at most {limit} characters"):
        _validate(*args)


def test_validate_accepts_values_of_exactly_the_limit() -> None:
    name, description, icon = "n" * MAX_NAME_LENGTH, "d" * MAX_DESCRIPTION_LENGTH, "i" * 100
    assert _validate(name, description, icon) == (name, description, icon)


def test_validate_counts_the_stripped_length() -> None:
    padded = " " + "n" * MAX_NAME_LENGTH + " "
    assert _validate(padded, "", None)[0] == "n" * MAX_NAME_LENGTH


def test_validate_checks_the_name_first() -> None:
    with pytest.raises(ValidationError, match="name must not be empty"):
        _validate("", "d" * (MAX_DESCRIPTION_LENGTH + 1), None)


# --- add ----------------------------------------------------------------------------------------


def test_add_returns_the_new_pie(world: World) -> None:
    pie = world.pies.add(world.alice, world.alice_isa, "Tech", "Big tech", "rocket")
    assert pie == Pie(pie.id, world.alice_isa, "Tech", "Big tech", "rocket")
    assert isinstance(pie.id, int)


def test_add_defaults_to_no_description_and_no_icon(world: World) -> None:
    pie = world.pies.add(world.alice, world.alice_isa, "Tech")
    assert (pie.description, pie.icon) == ("", None)


def test_add_strips_the_values(world: World) -> None:
    pie = world.pies.add(world.alice, world.alice_isa, "  Tech ", " d ", " rocket ")
    assert (pie.name, pie.description, pie.icon) == ("Tech", "d", "rocket")


def test_add_stores_a_blank_icon_as_none(world: World) -> None:
    assert world.pies.add(world.alice, world.alice_isa, "Tech", icon="  ").icon is None


def test_add_gives_each_pie_its_own_id(world: World) -> None:
    first = world.pies.add(world.alice, world.alice_isa, "Tech")
    second = world.pies.add(world.alice, world.alice_isa, "Energy")
    assert first.id != second.id


def test_add_refuses_an_empty_name(world: World) -> None:
    with pytest.raises(ValidationError, match="name must not be empty"):
        world.pies.add(world.alice, world.alice_isa, "  ")
    assert world.pies.for_account(world.alice, world.alice_isa) == []


def test_add_refuses_a_value_that_is_too_long(world: World) -> None:
    with pytest.raises(ValidationError, match="at most"):
        world.pies.add(world.alice, world.alice_isa, "n" * (MAX_NAME_LENGTH + 1))
    assert world.pies.for_account(world.alice, world.alice_isa) == []


def test_add_refuses_a_duplicate_name_in_the_same_account(world: World) -> None:
    world.pies.add(world.alice, world.alice_isa, "Tech")
    with pytest.raises(PieExistsError, match="already has a pie"):
        world.pies.add(world.alice, world.alice_isa, "Tech", "different")
    assert len(world.pies.for_account(world.alice, world.alice_isa)) == 1


def test_a_duplicate_is_found_after_stripping(world: World) -> None:
    world.pies.add(world.alice, world.alice_isa, "Tech")
    with pytest.raises(PieExistsError):
        world.pies.add(world.alice, world.alice_isa, "  Tech  ")


def test_the_same_name_may_be_used_in_another_account(world: World) -> None:
    world.pies.add(world.alice, world.alice_isa, "Tech")
    assert world.pies.add(world.alice, world.alice_lisa, "Tech").account_id == world.alice_lisa


def test_the_same_name_may_be_used_by_another_user(world: World) -> None:
    world.pies.add(world.alice, world.alice_isa, "Tech")
    assert world.pies.add(world.bob, world.bob_isa, "Tech").account_id == world.bob_isa


def test_add_to_an_unknown_account(world: World) -> None:
    with pytest.raises(UnknownAccountError, match="account not found"):
        world.pies.add(world.alice, 9999, "Tech")


def test_add_to_another_users_account(world: World) -> None:
    with pytest.raises(UnknownAccountError):
        world.pies.add(world.alice, world.bob_isa, "Tech")
    assert world.pies.for_account(world.bob, world.bob_isa) == []


def test_add_to_an_account_with_an_unknown_user(world: World) -> None:
    with pytest.raises(UnknownAccountError):
        world.pies.add(9999, world.alice_isa, "Tech")


def test_validation_comes_before_the_account_check(world: World) -> None:
    with pytest.raises(ValidationError):
        world.pies.add(world.alice, 9999, "")


def test_names_that_differ_only_in_case_are_the_same_pie(world: World) -> None:
    world.pies.add(world.alice, world.alice_isa, "Tech")
    with pytest.raises(PieExistsError):
        world.pies.add(world.alice, world.alice_isa, "tech")
    assert len(world.pies.for_account(world.alice, world.alice_isa)) == 1


# --- for_account --------------------------------------------------------------------------------


def test_an_account_starts_without_pies(world: World) -> None:
    assert world.pies.for_account(world.alice, world.alice_isa) == []


def test_pies_are_listed_oldest_first(world: World) -> None:
    for name in ("Zeta", "Alpha", "Mid"):
        world.pies.add(world.alice, world.alice_isa, name)
    assert [p.name for p in world.pies.for_account(world.alice, world.alice_isa)] == [
        "Zeta",
        "Alpha",
        "Mid",
    ]


def test_each_account_lists_only_its_own_pies(world: World) -> None:
    world.pies.add(world.alice, world.alice_isa, "Tech")
    world.pies.add(world.alice, world.alice_lisa, "Energy")
    assert [p.name for p in world.pies.for_account(world.alice, world.alice_isa)] == ["Tech"]
    assert [p.name for p in world.pies.for_account(world.alice, world.alice_lisa)] == ["Energy"]


def test_listed_pies_equal_the_added_ones(world: World) -> None:
    added = world.pies.add(world.alice, world.alice_isa, "Tech", "d", "rocket")
    assert world.pies.for_account(world.alice, world.alice_isa) == [added]


def test_listing_returns_a_new_list_each_time(world: World) -> None:
    world.pies.add(world.alice, world.alice_isa, "Tech")
    first = world.pies.for_account(world.alice, world.alice_isa)
    first.clear()
    assert len(world.pies.for_account(world.alice, world.alice_isa)) == 1


def test_for_account_with_an_unknown_account(world: World) -> None:
    with pytest.raises(UnknownAccountError):
        world.pies.for_account(world.alice, 9999)


def test_for_account_with_another_users_account(world: World) -> None:
    world.pies.add(world.bob, world.bob_isa, "Secret")
    with pytest.raises(UnknownAccountError):
        world.pies.for_account(world.alice, world.bob_isa)


# --- persistence and cleanup --------------------------------------------------------------------


def test_pies_are_kept_in_the_database_file(tmp_path: Path) -> None:
    path = tmp_path / "pies.db"
    world = World(path)
    added = world.pies.add(world.alice, world.alice_isa, "Tech", icon="rocket")
    assert PieStore(path).for_account(world.alice, world.alice_isa) == [added]


def test_the_store_creates_its_database(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "pies.db"
    PieStore(path)
    assert path.is_file()


def test_deleting_an_account_removes_its_pies(world: World) -> None:
    world.pies.add(world.alice, world.alice_isa, "Tech")
    world.pies.add(world.alice, world.alice_lisa, "Energy")
    world.accounts.delete(world.alice, world.alice_isa)
    assert world.pies._pies.for_account(world.alice_isa) == []
    assert [p.name for p in world.pies.for_account(world.alice, world.alice_lisa)] == ["Energy"]
    with pytest.raises(UnknownAccountError):
        world.pies.for_account(world.alice, world.alice_isa)


def test_module_exposes_the_store() -> None:
    assert pies.PieStore is PieStore
