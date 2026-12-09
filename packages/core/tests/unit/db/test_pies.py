from __future__ import annotations

import pytest

from equicast._db import Database, PieRepository, PieRow
from equicast._db import _pies as module
from equicast._db.models import PieTable
from equicast.errors import PieExistsError


@pytest.fixture
def repo(database: Database) -> PieRepository:
    return PieRepository(database)


def test_a_row_is_a_named_tuple_with_these_fields() -> None:
    assert PieRow._fields == ("id", "account_id", "name", "description", "icon")


def test_add_returns_the_stored_row(repo: PieRepository) -> None:
    row = repo.add(1, "Tech", "Big tech", "rocket")
    assert row == PieRow(row.id, 1, "Tech", "Big tech", "rocket")


def test_the_icon_may_be_missing(repo: PieRepository) -> None:
    assert repo.add(1, "Tech", "", None).icon is None


def test_add_gives_each_row_a_new_id(repo: PieRepository) -> None:
    assert repo.add(1, "A", "", None).id != repo.add(1, "B", "", None).id


def test_add_refuses_a_duplicate_name_in_the_same_account(repo: PieRepository) -> None:
    repo.add(1, "Tech", "", None)
    with pytest.raises(PieExistsError, match="already has a pie"):
        repo.add(1, "Tech", "other", "x")


@pytest.mark.parametrize("name", ["tech", "TECH", "tEcH"])
def test_names_are_unique_regardless_of_case(repo: PieRepository, name: str) -> None:
    repo.add(1, "Tech", "", None)
    with pytest.raises(PieExistsError):
        repo.add(1, name, "", None)


def test_the_same_name_is_fine_in_another_account(repo: PieRepository) -> None:
    repo.add(1, "Tech", "", None)
    assert repo.add(2, "Tech", "", None).account_id == 2


def test_a_failed_add_leaves_the_repository_usable(repo: PieRepository) -> None:
    repo.add(1, "Tech", "", None)
    with pytest.raises(PieExistsError):
        repo.add(1, "Tech", "", None)
    repo.add(1, "Energy", "", None)
    assert len(repo.for_account(1)) == 2


def test_for_account_lists_oldest_first_and_only_that_account(repo: PieRepository) -> None:
    for name in ("Zeta", "Alpha", "Mid"):
        repo.add(1, name, "", None)
    repo.add(2, "Other", "", None)
    assert [row.name for row in repo.for_account(1)] == ["Zeta", "Alpha", "Mid"]
    assert [row.name for row in repo.for_account(2)] == ["Other"]
    assert repo.for_account(3) == []


def test_delete_for_account_removes_only_that_account(repo: PieRepository) -> None:
    repo.add(1, "A", "", None)
    repo.add(1, "B", "", None)
    keep = repo.add(2, "A", "", None)
    repo.delete_for_account(1)
    assert repo.for_account(1) == []
    assert repo.for_account(2) == [keep]


def test_delete_for_an_account_without_pies_is_fine(repo: PieRepository) -> None:
    repo.delete_for_account(99)


def test_a_removed_name_can_be_added_again(repo: PieRepository) -> None:
    repo.add(1, "Tech", "", None)
    repo.delete_for_account(1)
    assert repo.add(1, "Tech", "", None).name == "Tech"


def test_the_row_helper_copies_a_table_object() -> None:
    table = PieTable(id=2, account_id=1, name="Tech", description="d", icon="i")
    assert module._row(table) == PieRow(2, 1, "Tech", "d", "i")
