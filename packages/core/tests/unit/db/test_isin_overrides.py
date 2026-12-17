from __future__ import annotations

import pytest

from equicast._db import Database
from equicast._db._ticker_mappings._isin_overrides import _IsinOverrideRepository
from equicast._db.models import IsinOverrideTable

VWRL = "IE00B3RBWM25"
APPLE = "US0378331005"


@pytest.fixture
def repo(database: Database) -> _IsinOverrideRepository:
    return _IsinOverrideRepository(database)


def test_a_missing_override_is_none(repo: _IsinOverrideRepository) -> None:
    assert repo.get(1, "VWRL", "LSE") is None


def test_an_override_can_be_stored_and_read(repo: _IsinOverrideRepository) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    assert repo.get(1, "VWRL", "LSE") == VWRL


def test_set_replaces_an_earlier_override(
    repo: _IsinOverrideRepository, database: Database
) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    repo.set(1, "VWRL", "LSE", APPLE)
    assert repo.get(1, "VWRL", "LSE") == APPLE
    with database.session() as session:
        assert session.query(IsinOverrideTable).count() == 1


def test_overrides_are_per_user(repo: _IsinOverrideRepository) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    assert repo.get(2, "VWRL", "LSE") is None
    repo.set(2, "VWRL", "LSE", APPLE)
    assert (repo.get(1, "VWRL", "LSE"), repo.get(2, "VWRL", "LSE")) == (VWRL, APPLE)


def test_overrides_are_per_exchange(repo: _IsinOverrideRepository) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    assert repo.get(1, "VWRL", "AMS") is None
    assert repo.get(1, "VWRL", "") is None


def test_an_empty_exchange_is_its_own_key(repo: _IsinOverrideRepository) -> None:
    repo.set(1, "VWRL", "", VWRL)
    assert repo.get(1, "VWRL", "") == VWRL
    assert repo.get(1, "VWRL", "LSE") is None


@pytest.mark.parametrize(
    ("ticker", "exchange"), [("vwrl", "LSE"), ("VWRL", "lse"), ("Vwrl", "Lse")]
)
def test_the_key_ignores_case(repo: _IsinOverrideRepository, ticker: str, exchange: str) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    assert repo.get(1, ticker, exchange) == VWRL


def test_setting_with_another_case_replaces_the_same_override(
    repo: _IsinOverrideRepository, database: Database
) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    repo.set(1, "vwrl", "lse", APPLE)
    assert repo.get(1, "VWRL", "LSE") == APPLE
    with database.session() as session:
        assert session.query(IsinOverrideTable).count() == 1


def test_delete_reports_whether_there_was_one(repo: _IsinOverrideRepository) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    assert repo.delete(2, "VWRL", "LSE") is False
    assert repo.delete(1, "VWRL", "AMS") is False
    assert repo.delete(1, "VWRL", "LSE") is True
    assert repo.delete(1, "VWRL", "LSE") is False
    assert repo.get(1, "VWRL", "LSE") is None


def test_delete_leaves_the_other_overrides(repo: _IsinOverrideRepository) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    repo.set(1, "AAPL", "NMS", APPLE)
    repo.delete(1, "VWRL", "LSE")
    assert repo.get(1, "AAPL", "NMS") == APPLE


def test_an_override_can_be_set_again_after_a_delete(repo: _IsinOverrideRepository) -> None:
    repo.set(1, "VWRL", "LSE", VWRL)
    repo.delete(1, "VWRL", "LSE")
    repo.set(1, "VWRL", "LSE", APPLE)
    assert repo.get(1, "VWRL", "LSE") == APPLE


def test_overrides_persist_for_a_new_repository(database: Database) -> None:
    _IsinOverrideRepository(database).set(1, "VWRL", "LSE", VWRL)
    assert _IsinOverrideRepository(database).get(1, "VWRL", "LSE") == VWRL
