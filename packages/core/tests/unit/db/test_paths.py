from pathlib import Path

import pytest

from equicast import db
from equicast.db import paths
from equicast.db.paths import (
    APP_DIR,
    COMPANY_DIR,
    DB_NAME,
    LOG_DIR,
    default_db_path,
    default_log_dir,
)


def test_the_names() -> None:
    assert (COMPANY_DIR, APP_DIR, DB_NAME, LOG_DIR) == (
        "ColdSoft Technologies",
        "equiCast",
        "equiCast.db",
        "logs",
    )


def test_the_database_is_under_local_app_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert default_db_path() == tmp_path / "ColdSoft Technologies" / "equiCast" / "equiCast.db"


def test_without_local_app_data_the_home_folder_is_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    assert default_db_path() == (
        tmp_path
        / "home"
        / ".local"
        / "share"
        / "ColdSoft Technologies"
        / "equiCast"
        / "equiCast.db"
    )


def test_an_empty_local_app_data_counts_as_unset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", "")
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    assert default_db_path().is_relative_to(tmp_path / "home" / ".local" / "share")


def test_the_log_folder_sits_next_to_the_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert default_log_dir() == tmp_path / "ColdSoft Technologies" / "equiCast" / "logs"
    assert default_log_dir().parent == default_db_path().parent


def test_the_paths_follow_the_environment_each_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "one"))
    first = default_db_path()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "two"))
    assert default_db_path() != first


def test_no_folder_is_created_by_asking(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "fresh"))
    default_db_path()
    default_log_dir()
    assert not (tmp_path / "fresh").exists()


def test_the_package_exports_the_helpers() -> None:
    assert db.default_db_path is paths.default_db_path
    assert db.default_log_dir is paths.default_log_dir
