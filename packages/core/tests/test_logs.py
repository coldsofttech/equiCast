"""Tests for the log files, the redaction and the log level setting."""

import logging
from pathlib import Path

import pytest

from equicast import AppSettingsStore, ValidationError
from equicast.logs import BACKUP_COUNT, delete_logs, redact, setup_logging


@pytest.fixture
def folder(tmp_path: Path):
    setup_logging("WARNING", tmp_path / "logs")
    yield tmp_path / "logs"
    for name in ("equicast", "equicast.market", "equicast.api", "equicast.desktop"):
        logging.getLogger(name).handlers.clear()


def _flush() -> None:
    for handler in logging.getLogger("equicast.market").handlers:
        handler.flush()


def test_each_package_writes_to_its_own_file(folder: Path) -> None:
    logging.getLogger("equicast.market").warning("market problem")
    logging.getLogger("equicast.desktop").warning("ui problem")
    logging.getLogger("equicast.other").warning("falls back")
    _flush()
    assert "equicast.market | market problem" in (folder / "market.log").read_text("utf-8")
    assert "equicast.desktop | ui problem" in (folder / "api.log").read_text("utf-8")
    assert "falls back" in (folder / "core.log").read_text("utf-8")
    assert not (folder / "desktop.log").exists()


def test_info_is_dropped_until_the_level_is_lowered(folder: Path, tmp_path: Path) -> None:
    core = logging.getLogger("equicast.core")
    core.info("quiet")
    assert "quiet" not in (folder / "core.log").read_text("utf-8")
    setup_logging("INFO", folder)
    core.info("lifecycle")
    assert "lifecycle" in (folder / "core.log").read_text("utf-8")


def test_libraries_stay_at_warning(folder: Path) -> None:
    setup_logging("DEBUG", folder)
    logging.getLogger("equicast.market").info("noise")
    _flush()
    assert "noise" not in (folder / "market.log").read_text("utf-8")


def test_secrets_are_masked() -> None:
    text = redact("password=hunter2 Authorization: Bearer abc.def " + "A" * 40)
    assert "hunter2" not in text
    assert "abc.def" not in text
    assert "A" * 40 not in text


def test_delete_logs_empties_active_and_removes_backups(folder: Path) -> None:
    logging.getLogger("equicast.market").warning("old")
    _flush()
    (folder / "market.log.1").write_text("backup", encoding="utf-8")
    delete_logs(folder)
    assert (folder / "market.log").read_text("utf-8") == ""
    assert not any((folder / f"market.log.{n}").exists() for n in range(1, BACKUP_COUNT + 1))
    logging.getLogger("equicast.market").warning("new")
    assert "new" in (folder / "market.log").read_text("utf-8")


def test_unwritable_folder_falls_back_to_console(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    setup_logging("WARNING", blocker / "logs")
    assert all(
        isinstance(h, logging.StreamHandler) for h in logging.getLogger("equicast.api").handlers
    )
    logging.getLogger("equicast.api").handlers.clear()


def test_log_level_is_stored_and_validated(tmp_path: Path) -> None:
    store = AppSettingsStore(tmp_path / "test.db")
    assert store.log_level == "WARNING"
    store.set_log_level("DEBUG")
    assert AppSettingsStore(tmp_path / "test.db").log_level == "DEBUG"
    with pytest.raises(ValidationError):
        store.set_log_level("TRACE")
