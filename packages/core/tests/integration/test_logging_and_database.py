"""The log files, the log level setting and the database file itself."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast import DatabaseError, ValidationError, setup_logging
from equicast._db import Database, default_db_path, default_log_dir
from equicast.settings._app import _AppSettingsStore
from equicast.users._store._store import _UserStore

_NAMES = ("equicast", "equicast.api", "equicast.market", "equicast.metrics", "equicast.screener")


@pytest.fixture
def clean_logging() -> Iterator[None]:
    """Give the loggers back as they were, and keep pytest's capture handlers off them."""
    from equicast import _logs as logs

    saved = {
        n: (
            list(logging.getLogger(n).handlers),
            logging.getLogger(n).level,
            logging.getLogger(n).propagate,
        )
        for n in _NAMES
    }
    for name in _NAMES:
        logging.getLogger(name).propagate = True
    yield
    for handler in list(logs._handlers.values()):
        handler.close()
    logs._handlers.clear()
    for name, (handlers, level, propagate) in saved.items():
        target = logging.getLogger(name)
        target.handlers[:] = handlers
        target.setLevel(level)
        target.propagate = propagate


def test_the_default_locations_sit_under_theapp_data_folder(app_data: Path) -> None:
    assert default_db_path() == app_data / "ColdSoft Technologies" / "equiCast" / "equiCast.db"
    assert default_log_dir() == app_data / "ColdSoft Technologies" / "equiCast" / "logs"


def test_stores_without_a_path_share_the_default_database(app_data: Path) -> None:
    created = _UserStore().register("alice", "correct horse")
    assert default_db_path().is_file()
    assert _UserStore().authenticate("alice", "correct horse") == created
    assert _AppSettingsStore().log_level == "WARNING"


def test_the_log_level_setting_changes_what_reaches_the_files(
    clean_logging: None, db_path: Path, tmp_path: Path
) -> None:
    settings = _AppSettingsStore(db_path)
    folder = tmp_path / "logs"
    setup_logging(settings.log_level, folder)
    api = logging.getLogger("equicast.api")

    api.info("hidden at first")
    api.warning("loud")
    settings.set_log_level("INFO")
    api.info("now visible")
    settings.set_log_level("WARNING")
    api.info("hidden again")

    lines = (folder / "api.log").read_text("utf-8").splitlines()
    assert [line.rsplit(" | ", 1)[1] for line in lines] == ["loud", "now visible"]


def test_the_stored_level_is_applied_on_the_next_start(
    clean_logging: None, db_path: Path, tmp_path: Path
) -> None:
    _AppSettingsStore(db_path).set_log_level("DEBUG")
    setup_logging(_AppSettingsStore(db_path).log_level, tmp_path / "logs")
    assert logging.getLogger("equicast.api").level == logging.DEBUG
    assert logging.getLogger("equicast.market").level == logging.WARNING


def test_an_unsupported_level_is_refused_and_the_old_one_stays(db_path: Path) -> None:
    settings = _AppSettingsStore(db_path)
    settings.set_log_level("INFO")
    with pytest.raises(ValidationError):
        settings.set_log_level("TRACE")
    assert _AppSettingsStore(db_path).log_level == "INFO"


def test_secrets_never_reach_the_log_files(clean_logging: None, tmp_path: Path) -> None:
    setup_logging("WARNING", tmp_path / "logs")
    logging.getLogger("equicast.api").warning("login failed password=hunter2 token=abc123")
    try:
        raise RuntimeError("api_key=SECRET1234")
    except RuntimeError:
        logging.getLogger("equicast.market").exception("boom")
    from equicast import _logs as logs

    for handler in logs._handlers.values():
        handler.flush()
    everything = "".join(p.read_text("utf-8") for p in (tmp_path / "logs").glob("*.log"))
    for secret in ("hunter2", "abc123", "SECRET1234"):
        assert secret not in everything
    assert "password=***" in everything


def test_deleting_the_logs_empties_the_files_and_logging_goes_on(
    clean_logging: None, db_path: Path, app_data: Path
) -> None:
    setup_logging("WARNING", default_log_dir())
    api = logging.getLogger("equicast.api")
    api.warning("before")
    (default_log_dir() / "api.log.1").write_text("old backup", encoding="utf-8")

    _AppSettingsStore(db_path).delete_logs()

    assert (default_log_dir() / "api.log").read_text("utf-8") == ""
    assert not (default_log_dir() / "api.log.1").exists()
    api.warning("after")
    assert "after" in (default_log_dir() / "api.log").read_text("utf-8")


def test_an_older_database_is_brought_up_to_date_with_its_data_kept(db_path: Path) -> None:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine

    from equicast._db import _database as database_module

    config = Config()
    migrations = Path(database_module.__file__).parent / "_migrations"
    config.set_main_option("script_location", str(migrations))
    engine = create_engine(f"sqlite:///{db_path}")
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0001")
    engine.dispose()
    raw = sqlite3.connect(db_path)
    raw.execute("INSERT INTO users (username, salt, password_hash) VALUES ('alice', x'01', x'02')")
    raw.commit()
    raw.close()

    store = _UserStore(db_path)  # opening it runs the migrations
    assert store.usernames() == ["alice"]
    user = store.update_profile(1, "alice", "Alice", "", None, None)
    assert (user.first_name, user.currency, user.news_days) == ("Alice", "GBP", 30)


def test_a_file_that_is_not_a_database_is_reported(db_path: Path) -> None:
    db_path.write_bytes(b"definitely not sqlite" * 50)
    with pytest.raises(DatabaseError):
        _UserStore(db_path)


def test_the_database_file_is_created_with_its_folders(tmp_path: Path) -> None:
    path = tmp_path / "a" / "b" / "equicast._db"
    Database(path)
    assert path.is_file()
