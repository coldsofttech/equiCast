from __future__ import annotations

import pytest

from equicast._db import AccountRepository, AccountRow, Database
from equicast._db import _accounts as module
from equicast._db.models import AccountTable
from equicast.errors import AccountExistsError


@pytest.fixture
def repo(database: Database) -> AccountRepository:
    return AccountRepository(database)


def add(
    repo: AccountRepository, user_id: int = 1, name: str = "My ISA", **fields: object
) -> AccountRow:
    values: dict[str, object] = {
        "account_type": "ISA",
        "description": "",
        "vendor": "",
        "icon": None,
    }
    values.update(fields)
    return repo.add(user_id, name, **values)  # type: ignore[arg-type]


def test_a_row_is_a_named_tuple_with_these_fields() -> None:
    assert AccountRow._fields == (
        "id",
        "user_id",
        "name",
        "account_type",
        "description",
        "vendor",
        "icon",
    )


def test_add_returns_the_stored_row(repo: AccountRepository) -> None:
    row = add(repo, description="d", vendor="v", icon="bank", account_type="GIA")
    assert row == AccountRow(row.id, 1, "My ISA", "GIA", "d", "v", "bank")
    assert isinstance(row.id, int)


def test_add_gives_each_row_a_new_id(repo: AccountRepository) -> None:
    assert add(repo, name="One").id != add(repo, name="Two").id


def test_ids_are_not_reused_after_a_delete(repo: AccountRepository) -> None:
    first = add(repo, name="One")
    repo.delete(1, first.id)
    assert add(repo, name="Two").id > first.id


def test_add_refuses_a_duplicate_name_for_the_same_user(repo: AccountRepository) -> None:
    add(repo)
    with pytest.raises(AccountExistsError, match="already have an account"):
        add(repo, account_type="GIA")


@pytest.mark.parametrize("name", ["my isa", "MY ISA", "My Isa"])
def test_names_are_unique_regardless_of_case(repo: AccountRepository, name: str) -> None:
    add(repo)
    with pytest.raises(AccountExistsError):
        add(repo, name=name)


def test_the_same_name_is_fine_for_another_user(repo: AccountRepository) -> None:
    add(repo, user_id=1)
    assert add(repo, user_id=2).user_id == 2


def test_a_failed_add_leaves_the_repository_usable(repo: AccountRepository) -> None:
    add(repo)
    with pytest.raises(AccountExistsError):
        add(repo)
    assert add(repo, name="Other").name == "Other"
    assert len(repo.for_user(1)) == 2


def test_for_user_lists_oldest_first_and_only_the_users(repo: AccountRepository) -> None:
    for name in ("Zeta", "Alpha", "Mid"):
        add(repo, name=name)
    add(repo, user_id=2, name="Other")
    assert [row.name for row in repo.for_user(1)] == ["Zeta", "Alpha", "Mid"]
    assert [row.name for row in repo.for_user(2)] == ["Other"]
    assert repo.for_user(3) == []


def test_find_returns_the_users_account(repo: AccountRepository) -> None:
    row = add(repo)
    assert repo.find(1, row.id) == row


def test_find_ignores_another_users_account(repo: AccountRepository) -> None:
    row = add(repo)
    assert repo.find(2, row.id) is None
    assert repo.find(1, 9999) is None


def test_update_overwrites_the_details(repo: AccountRepository) -> None:
    row = add(repo, description="old", vendor="old", icon="old")
    updated = repo.update(1, row.id, "New", "GIA", "d", "v", None)
    assert updated == AccountRow(row.id, 1, "New", "GIA", "d", "v", None)
    assert repo.find(1, row.id) == updated


def test_update_may_keep_the_same_name(repo: AccountRepository) -> None:
    row = add(repo)
    updated = repo.update(1, row.id, "My ISA", "GIA", "", "", None)
    assert updated is not None
    assert updated.account_type == "GIA"


def test_update_refuses_a_name_used_by_another_account(repo: AccountRepository) -> None:
    add(repo, name="One")
    two = add(repo, name="Two")
    with pytest.raises(AccountExistsError):
        repo.update(1, two.id, "one", "ISA", "", "", None)
    found = repo.find(1, two.id)
    assert found is not None
    assert found.name == "Two"


def test_update_returns_none_for_a_missing_or_foreign_account(repo: AccountRepository) -> None:
    row = add(repo)
    assert repo.update(1, 9999, "X", "ISA", "", "", None) is None
    assert repo.update(2, row.id, "X", "ISA", "", "", None) is None
    assert repo.find(1, row.id) == row


def test_delete_reports_whether_a_row_was_removed(repo: AccountRepository) -> None:
    row = add(repo)
    assert repo.delete(2, row.id) is False
    assert repo.delete(1, 9999) is False
    assert repo.delete(1, row.id) is True
    assert repo.delete(1, row.id) is False
    assert repo.for_user(1) == []


def test_delete_leaves_the_other_rows(repo: AccountRepository) -> None:
    keep = add(repo, name="Keep")
    gone = add(repo, name="Gone")
    repo.delete(1, gone.id)
    assert repo.for_user(1) == [keep]


def test_values_are_stored_as_given(repo: AccountRepository) -> None:
    row = add(repo, name="  padded  ", description="x" * 600)
    assert (row.name, len(row.description)) == ("  padded  ", 600)


def test_the_row_helper_copies_a_table_object() -> None:
    table = AccountTable(
        id=3, user_id=1, name="n", account_type="ISA", description="d", vendor="v", icon=None
    )
    assert module._row(table) == AccountRow(3, 1, "n", "ISA", "d", "v", None)
