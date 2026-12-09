"""Tests for the log files, the redaction and the log level setting."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast import ValidationError
from equicast._logs import _BACKUP_COUNT, _delete_logs, _redact, setup_logging
from equicast.settings._app import _AppSettingsStore


@pytest.fixture
def folder(tmp_path: Path) -> Iterator[Path]:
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
    text = _redact("password=hunter2 Authorization: Bearer abc.def " + "A" * 40)
    assert "hunter2" not in text
    assert "abc.def" not in text
    assert "A" * 40 not in text


def test_delete_logs_empties_active_and_removes_backups(folder: Path) -> None:
    logging.getLogger("equicast.market").warning("old")
    _flush()
    (folder / "market.log.1").write_text("backup", encoding="utf-8")
    _delete_logs(folder)
    assert (folder / "market.log").read_text("utf-8") == ""
    assert not any((folder / f"market.log.{n}").exists() for n in range(1, _BACKUP_COUNT + 1))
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
    store = _AppSettingsStore(tmp_path / "test.db")
    assert store.log_level == "WARNING"
    store.set_log_level("DEBUG")
    assert _AppSettingsStore(tmp_path / "test.db").log_level == "DEBUG"
    with pytest.raises(ValidationError):
        store.set_log_level("TRACE")


# --- more of the redaction, the levels, the handlers and the cleanup ----------------------------

import time  # noqa: E402

from equicast import _logs as logs  # noqa: E402
from equicast._db import _paths as paths  # noqa: E402
from equicast._logs import (  # noqa: E402
    _FORMAT,
    _MAX_BYTES,
    DEFAULT_LOG_LEVEL,
    LOG_LEVELS,
    _apply_level,
    _RedactionFilter,
)

_NAMES = (
    "equicast",
    "equicast.core",
    "equicast.market",
    "equicast.metrics",
    "equicast.screener",
    "equicast.api",
    "equicast.desktop",
    "uvicorn",
    "fastapi",
    "yfinance",
    "urllib3",
)


@pytest.fixture
def isolated() -> Iterator[None]:
    """Restore every logger setup_logging touches, and the module's handler registry."""
    saved = {
        name: (list(lg.handlers), lg.level, lg.propagate)
        for name in _NAMES
        for lg in [logging.getLogger(name)]
    }
    logs._handlers.clear()
    for name in _NAMES:
        lg = logging.getLogger(name)
        lg.handlers[:] = [h for h in lg.handlers if isinstance(h, logging.NullHandler)]
        # Start from a logger that propagates, as a fresh process has it, so pytest does not
        # attach its capture handlers to it and format records before the redaction filter.
        lg.propagate = True
    yield
    for handler in list(logs._handlers.values()):
        handler.close()
    logs._handlers.clear()
    for name, (handlers, level, propagate) in saved.items():
        target = logging.getLogger(name)
        target.handlers[:] = handlers
        target.setLevel(level)
        target.propagate = propagate


def _file_handlers(name: str) -> list[logging.Handler]:
    return [h for h in logging.getLogger(name).handlers if not isinstance(h, logging.NullHandler)]


def _read(path: Path) -> str:
    for handler in logs._handlers.values():
        handler.flush()
    return path.read_text("utf-8")


# constants


def test_constants() -> None:
    assert LOG_LEVELS == ("WARNING", "INFO", "DEBUG")
    assert DEFAULT_LOG_LEVEL == "WARNING"
    assert _MAX_BYTES == 10 * 1024 * 1024
    assert _BACKUP_COUNT == 4


def test_the_core_logger_has_a_null_handler() -> None:
    assert logs._logger.name == "equicast.core"
    assert any(isinstance(h, logging.NullHandler) for h in logs._logger.handlers)


# redact


@pytest.mark.parametrize(
    ("text", "leaked"),
    [
        ("password=hunter2", "hunter2"),
        ("PASSWORD: hunter2", "hunter2"),
        ("passwd = hunter2", "hunter2"),
        ("pwd=hunter2", "hunter2"),
        ("token=abc123", "abc123"),
        ("secret: s3cr3t", "s3cr3t"),
        ("api_key=XYZ789", "XYZ789"),
        ("api-key: XYZ789", "XYZ789"),
        ("apikey=XYZ789", "XYZ789"),
        ("Authorization: Bearer abc.def-ghi", "abc.def-ghi"),
        ("Authorization=Bearer abc.def-ghi", "abc.def-ghi"),
        ("curl -H 'Bearer eyJhbGciOi.payload.sig'", "eyJhbGciOi"),
        ("a" * 32, "a" * 32),
        ("id=" + "Zz0_-" * 8, "Zz0_-" * 8),
    ],
)
def test_redact_masks_secrets(text: str, leaked: str) -> None:
    result = _redact(text)
    assert leaked not in result
    assert "***" in result


def test_redact_keeps_the_key_and_separator() -> None:
    assert _redact("password=hunter2") == "password=***"
    assert _redact("token: abc") == "token: ***"


def test_redact_stops_at_a_separator() -> None:
    assert _redact("password=hunter2, user=bob") == "password=***, user=bob"
    assert _redact("token=abc&page=2") == "token=***&page=2"
    assert _redact("secret=abc;next") == "secret=***;next"


@pytest.mark.parametrize(
    "text",
    ["", "plain message", "loaded 12 symbols", "a" * 31, "user=bob page=2", "passwords are great"],
)
def test_redact_leaves_ordinary_text_alone(text: str) -> None:
    assert _redact(text) == text


def test_redact_masks_several_secrets_in_one_line() -> None:
    result = _redact("password=one token=two")
    assert "one" not in result
    assert "two" not in result


# the filter


def _record(msg: str, *args: object, exc_info: object = None) -> logging.LogRecord:
    return logging.LogRecord("equicast", logging.WARNING, __file__, 1, msg, args, exc_info)  # type: ignore[arg-type]


def test_the_filter_keeps_every_record() -> None:
    assert _RedactionFilter().filter(_record("hello")) is True


def test_the_filter_masks_the_formatted_message() -> None:
    record = _record("login with %s", "password=hunter2")
    _RedactionFilter().filter(record)
    assert record.getMessage() == "login with password=***"
    assert record.args is None


def test_the_filter_masks_the_traceback() -> None:
    try:
        raise RuntimeError("password=hunter2")
    except RuntimeError:
        import sys

        record = _record("failed", exc_info=sys.exc_info())
    _RedactionFilter().filter(record)
    assert "hunter2" not in record.exc_text  # type: ignore[operator]
    assert "RuntimeError" in record.exc_text  # type: ignore[operator]


def test_the_filter_keeps_an_existing_traceback_text() -> None:
    record = _record("failed")
    record.exc_info = (RuntimeError, RuntimeError("x"), None)
    record.exc_text = "already formatted"
    _RedactionFilter().filter(record)
    assert record.exc_text == "already formatted"


# _normalise / apply_level


@pytest.mark.parametrize(
    ("level", "number"),
    [
        ("WARNING", logging.WARNING),
        ("INFO", logging.INFO),
        ("DEBUG", logging.DEBUG),
        ("info", logging.INFO),
        ("Debug", logging.DEBUG),
        ("ERROR", logging.WARNING),
        ("nonsense", logging.WARNING),
        ("", logging.WARNING),
    ],
)
def test_normalise(level: str, number: int) -> None:
    assert logs._normalise(level) == number


def test_apply_level_sets_the_levelled_loggers(isolated: None) -> None:
    _apply_level("DEBUG")
    for name in ("equicast", "equicast.api", "equicast.desktop", "uvicorn", "fastapi"):
        assert logging.getLogger(name).level == logging.DEBUG


def test_apply_level_holds_the_libraries_at_warning(isolated: None) -> None:
    _apply_level("DEBUG")
    for name in ("equicast.market", "equicast.metrics", "equicast.screener", "yfinance", "urllib3"):
        assert logging.getLogger(name).level == logging.WARNING


def test_apply_level_can_be_lowered_and_raised_again(isolated: None) -> None:
    _apply_level("INFO")
    assert logging.getLogger("equicast").level == logging.INFO
    _apply_level("WARNING")
    assert logging.getLogger("equicast").level == logging.WARNING


# setup_logging


def test_setup_creates_the_folder_and_every_file(isolated: None, tmp_path: Path) -> None:
    folder = tmp_path / "a" / "b"
    setup_logging("WARNING", folder)
    assert {p.name for p in folder.iterdir()} == {
        "core.log",
        "market.log",
        "metrics.log",
        "screener.log",
        "api.log",
    }


def test_setup_uses_the_default_folder_without_a_directory(
    isolated: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "default_log_dir", lambda: tmp_path / "default")
    setup_logging()
    assert (tmp_path / "default" / "core.log").is_file()


def test_loggers_that_share_a_file_share_a_handler(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    api = set(map(id, _file_handlers("equicast.api")))
    desktop = set(map(id, _file_handlers("equicast.desktop")))
    uvicorn = set(map(id, _file_handlers("uvicorn")))
    assert api == desktop == uvicorn
    assert len(logs._handlers) == 5


def test_records_do_not_propagate_to_the_parent(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    assert all(not logging.getLogger(name).propagate for name in _NAMES if name != "equicast.core")


def test_each_record_is_written_once_in_the_expected_format(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    logging.getLogger("equicast.market").warning("hello")
    lines = _read(tmp_path / "market.log").splitlines()
    assert len(lines) == 1
    assert lines[0].endswith("| WARNING | equicast.market | hello")
    assert time.strftime("%Y") in lines[0]
    assert "%(asctime)s" in _FORMAT


def test_secrets_are_masked_in_the_file(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    logging.getLogger("equicast.api").warning("login password=hunter2 failed")
    text = _read(tmp_path / "api.log")
    assert "hunter2" not in text
    assert "password=***" in text


def test_formatting_arguments_are_masked_too(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    logging.getLogger("equicast.api").warning("sent %s", "token=abc123")
    assert "abc123" not in _read(tmp_path / "api.log")


def test_exceptions_are_logged_with_a_masked_traceback(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    try:
        raise RuntimeError("password=hunter2")
    except RuntimeError:
        logging.getLogger("equicast.api").exception("boom")
    text = _read(tmp_path / "api.log")
    assert "Traceback" in text
    assert "hunter2" not in text


def test_setup_replaces_the_earlier_handlers(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path / "one")
    first = _file_handlers("equicast.market")
    setup_logging("WARNING", tmp_path / "two")
    second = _file_handlers("equicast.market")
    assert not any(handler in second for handler in first)
    logging.getLogger("equicast.market").warning("moved")
    assert "moved" in _read(tmp_path / "two" / "market.log")
    assert "moved" not in _read(tmp_path / "one" / "market.log")


def test_setup_twice_does_not_write_duplicates(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    setup_logging("WARNING", tmp_path)
    logging.getLogger("equicast.market").warning("once")
    assert _read(tmp_path / "market.log").count("once") == 1


def test_setup_applies_the_level(isolated: None, tmp_path: Path) -> None:
    setup_logging("DEBUG", tmp_path)
    assert logging.getLogger("equicast.api").level == logging.DEBUG
    assert logging.getLogger("equicast.market").level == logging.WARNING


def test_a_file_handler_rotates_at_the_limits(isolated: None, tmp_path: Path) -> None:
    from logging.handlers import RotatingFileHandler

    setup_logging("WARNING", tmp_path)
    [handler] = _file_handlers("equicast.market")
    assert isinstance(handler, RotatingFileHandler)
    assert handler.maxBytes == _MAX_BYTES
    assert handler.backupCount == _BACKUP_COUNT


def test_the_handler_helper_falls_back_to_the_console_on_errors(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    handler = logs._handler_for(blocker / "sub" / "x.log")
    assert type(handler) is logging.StreamHandler
    assert any(isinstance(f, _RedactionFilter) for f in handler.filters)
    handler.close()


def test_the_handler_helper_formats_and_filters(tmp_path: Path) -> None:
    handler = logs._handler_for(tmp_path / "x.log")
    assert handler.formatter is not None
    assert handler.formatter._fmt == _FORMAT
    assert any(isinstance(f, _RedactionFilter) for f in handler.filters)
    handler.close()


# delete_logs


def test_delete_logs_clears_every_file_and_backup(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    for name in ("core.log", "market.log", "api.log"):
        (tmp_path / name).write_text("old", encoding="utf-8")
        for n in range(1, _BACKUP_COUNT + 1):
            (tmp_path / f"{name}.{n}").write_text("backup", encoding="utf-8")
    _delete_logs(tmp_path)
    for name in ("core.log", "market.log", "api.log"):
        assert (tmp_path / name).read_text("utf-8") == ""
        assert not any((tmp_path / f"{name}.{n}").exists() for n in range(1, _BACKUP_COUNT + 1))


def test_delete_logs_leaves_other_files_alone(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    (tmp_path / "notes.txt").write_text("keep", encoding="utf-8")
    _delete_logs(tmp_path)
    assert (tmp_path / "notes.txt").read_text("utf-8") == "keep"


def test_delete_logs_does_not_create_missing_files(isolated: None, tmp_path: Path) -> None:
    folder = tmp_path / "empty"
    folder.mkdir()
    _delete_logs(folder)
    assert list(folder.iterdir()) == []


def test_delete_logs_uses_the_default_folder(
    isolated: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "core.log").write_text("old", encoding="utf-8")
    monkeypatch.setattr(paths, "default_log_dir", lambda: tmp_path)
    _delete_logs()
    assert (tmp_path / "core.log").read_text("utf-8") == ""


def test_logging_continues_after_delete_logs(isolated: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path)
    logging.getLogger("equicast.api").warning("before")
    _delete_logs(tmp_path)
    logging.getLogger("equicast.api").warning("after")
    text = (tmp_path / "api.log").read_text("utf-8")
    assert "after" in text
    assert "before" not in text
