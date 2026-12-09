from __future__ import annotations

import pytest

from equicast._db import AppSettingsRepository, Database
from equicast._db.models import AppSettingTable


@pytest.fixture
def repo(database: Database) -> AppSettingsRepository:
    return AppSettingsRepository(database)


def test_a_missing_key_is_none(repo: AppSettingsRepository) -> None:
    assert repo.get("log_level") is None


def test_a_value_can_be_stored_and_read(repo: AppSettingsRepository) -> None:
    repo.set("log_level", "DEBUG")
    assert repo.get("log_level") == "DEBUG"


def test_set_replaces_an_earlier_value(repo: AppSettingsRepository) -> None:
    repo.set("log_level", "DEBUG")
    repo.set("log_level", "INFO")
    assert repo.get("log_level") == "INFO"


def test_replacing_does_not_add_a_second_row(
    repo: AppSettingsRepository, database: Database
) -> None:
    repo.set("k", "1")
    repo.set("k", "2")
    with database.session() as session:
        assert session.query(AppSettingTable).count() == 1


def test_keys_are_independent(repo: AppSettingsRepository) -> None:
    repo.set("a", "1")
    repo.set("b", "2")
    assert (repo.get("a"), repo.get("b")) == ("1", "2")


def test_keys_are_case_sensitive(repo: AppSettingsRepository) -> None:
    repo.set("Key", "1")
    assert repo.get("key") is None


@pytest.mark.parametrize("value", ["", " ", "x" * 5000, "ünï", "multi\nline"])
def test_any_text_value_round_trips(repo: AppSettingsRepository, value: str) -> None:
    repo.set("k", value)
    assert repo.get("k") == value


def test_an_empty_value_is_not_a_missing_one(repo: AppSettingsRepository) -> None:
    repo.set("k", "")
    assert repo.get("k") == ""


def test_values_persist_for_a_new_repository(database: Database) -> None:
    AppSettingsRepository(database).set("k", "v")
    assert AppSettingsRepository(database).get("k") == "v"


def test_the_table_columns() -> None:
    assert AppSettingTable.__tablename__ == "app_settings"
    assert [c.name for c in AppSettingTable.__table__.columns] == ["key", "value"]
