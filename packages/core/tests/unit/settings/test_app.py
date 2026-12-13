from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast import _logs as logs
from equicast._logs import DEFAULT_LOG_LEVEL, LOG_LEVELS
from equicast.errors import ValidationError
from equicast.settings import _app as app
from equicast.settings._app import _AppSettingsStore

_LOGGERS = ("equicast", "equicast.api", "equicast.desktop", "uvicorn", "fastapi", "equicast.market")


@pytest.fixture(autouse=True)
def _keep_logger_levels() -> Iterator[None]:
    """Put every logger the setting touches back as it was."""
    saved = {name: logging.getLogger(name).level for name in _LOGGERS}
    yield
    for name, level in saved.items():
        logging.getLogger(name).setLevel(level)


@pytest.fixture
def store(tmp_path: Path) -> _AppSettingsStore:
    return _AppSettingsStore(tmp_path / "app.db")


def test_the_store_is_exported_from_the_package() -> None:
    assert _AppSettingsStore is app._AppSettingsStore


def test_the_default_level_is_warning(store: _AppSettingsStore) -> None:
    assert store.log_level == "WARNING" == DEFAULT_LOG_LEVEL


@pytest.mark.parametrize("level", LOG_LEVELS)
def test_each_supported_level_can_be_chosen(store: _AppSettingsStore, level: str) -> None:
    store.set_log_level(level)
    assert store.log_level == level


def test_the_level_can_be_changed_again(store: _AppSettingsStore) -> None:
    store.set_log_level("DEBUG")
    store.set_log_level("INFO")
    assert store.log_level == "INFO"


@pytest.mark.parametrize("level", ["", "TRACE", "debug", "Warning", "ERROR", " INFO", "INFO "])
def test_an_unsupported_level_is_refused_and_not_stored(
    store: _AppSettingsStore, level: str
) -> None:
    store.set_log_level("INFO")
    with pytest.raises(ValidationError, match="log level must be one of: WARNING, INFO, DEBUG"):
        store.set_log_level(level)
    assert store.log_level == "INFO"


def test_choosing_a_level_applies_it_at_once(
    store: _AppSettingsStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    applied: list[str] = []
    monkeypatch.setattr(logs, "_apply_level", applied.append)
    store.set_log_level("DEBUG")
    assert applied == ["DEBUG"]


def test_a_refused_level_is_not_applied(
    store: _AppSettingsStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    applied: list[str] = []
    monkeypatch.setattr(logs, "_apply_level", applied.append)
    with pytest.raises(ValidationError):
        store.set_log_level("TRACE")
    assert applied == []


def test_choosing_a_level_changes_the_real_loggers(store: _AppSettingsStore) -> None:
    store.set_log_level("DEBUG")
    assert logging.getLogger("equicast.api").level == logging.DEBUG
    assert logging.getLogger("equicast.market").level == logging.WARNING
    store.set_log_level("WARNING")
    assert logging.getLogger("equicast.api").level == logging.WARNING


def test_the_level_is_kept_in_the_database_file(tmp_path: Path) -> None:
    path = tmp_path / "app.db"
    _AppSettingsStore(path).set_log_level("INFO")
    assert _AppSettingsStore(path).log_level == "INFO"


def test_two_stores_on_one_file_share_the_setting(tmp_path: Path) -> None:
    first, second = _AppSettingsStore(tmp_path / "app.db"), _AppSettingsStore(tmp_path / "app.db")
    first.set_log_level("DEBUG")
    assert second.log_level == "DEBUG"


def test_separate_files_keep_separate_settings(tmp_path: Path) -> None:
    _AppSettingsStore(tmp_path / "one.db").set_log_level("DEBUG")
    assert _AppSettingsStore(tmp_path / "two.db").log_level == "WARNING"


def test_an_unknown_stored_value_reads_as_the_default(store: _AppSettingsStore) -> None:
    store._settings.set("log_level", "VERBOSE")
    assert store.log_level == DEFAULT_LOG_LEVEL


def test_an_empty_stored_value_reads_as_the_default(store: _AppSettingsStore) -> None:
    store._settings.set("log_level", "")
    assert store.log_level == DEFAULT_LOG_LEVEL


def test_the_store_creates_its_database(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "app.db"
    _AppSettingsStore(path)
    assert path.is_file()


def test_delete_logs_asks_for_the_logs_to_be_removed(
    store: _AppSettingsStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[int] = []
    monkeypatch.setattr(logs, "_delete_logs", lambda: calls.append(1))
    store.delete_logs()
    assert calls == [1]


def test_delete_logs_empties_the_files_of_the_default_folder(
    store: _AppSettingsStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast._db import _paths as paths

    (tmp_path / "core.log").write_text("old", encoding="utf-8")
    (tmp_path / "core.log.1").write_text("backup", encoding="utf-8")
    monkeypatch.setattr(paths, "default_log_dir", lambda: tmp_path)
    store.delete_logs()
    assert (tmp_path / "core.log").read_text("utf-8") == ""
    assert not (tmp_path / "core.log.1").exists()
