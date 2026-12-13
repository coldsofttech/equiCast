from pathlib import Path

import pytest
from sqlalchemy import text

from equicast.errors._screener import (
    ScreenerDatabaseError,
)
from equicast.screener._models import Listing, ScreenFilter
from equicast.screener._store import ScreenerStore


def test_the_database_is_not_opened_until_it_is_used(store: ScreenerStore, tmp_path: Path) -> None:
    assert not (tmp_path / "cache" / "screener.db").exists()

    store._counts()

    assert (tmp_path / "cache" / "screener.db").is_file()


def test_the_database_is_opened_once(store: ScreenerStore) -> None:
    store._counts()
    first = store._database

    store._counts()

    assert store._database is first


def test_a_database_error_is_reported_as_a_screener_error(store: ScreenerStore) -> None:
    with (
        pytest.raises(ScreenerDatabaseError, match="the Screener's data failed"),
        store._connect() as db,
    ):
        db.execute(text("SELECT * FROM missing_table"))


def test_other_errors_pass_through_untouched(store: ScreenerStore) -> None:
    with pytest.raises(ZeroDivisionError), store._connect():
        1 / 0  # noqa: B018


def test_changes_are_committed_when_the_block_ends(store: ScreenerStore, tmp_path: Path) -> None:
    store._set_meta("mode", "daily")

    assert ScreenerStore(tmp_path / "cache" / "screener.db")._get_meta("mode") == "daily"


def _delete_cache(path: Path) -> None:
    for suffix in ("", "-wal", "-shm"):
        path.with_name(path.name + suffix).unlink(missing_ok=True)


def test_a_deleted_file_is_recreated_as_an_empty_cache(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    path = tmp_path / "cache" / "screener.db"
    assert stocked._counts() == (3, 3)
    _delete_cache(path)

    assert stocked.query(ScreenFilter()).rows == ()
    assert stocked._counts() == (0, 0)
    assert stocked._get_meta("last_completed") is None
    assert path.is_file()


def test_a_file_left_empty_by_a_reconnect_is_given_its_tables(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    path = tmp_path / "cache" / "screener.db"
    stocked._counts()
    _delete_cache(path)
    path.touch()  # what a silent reconnect leaves behind: a file with no tables

    assert stocked._counts() == (0, 0)


def test_stale_write_ahead_files_of_a_deleted_file_are_removed(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    path = tmp_path / "cache" / "screener.db"
    stocked._counts()
    path.unlink()
    wal = path.with_name(path.name + "-wal")
    wal.write_bytes(b"stale")
    path.with_name(path.name + "-shm").write_bytes(b"stale")

    assert stocked._counts() == (0, 0)
    assert not wal.exists() or wal.read_bytes() != b"stale"


def test_a_cache_deleted_after_use_can_be_filled_again(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    _delete_cache(tmp_path / "cache" / "screener.db")

    stocked._sync_listings([Listing("IBM", "IBM", "EQUITY", exchange="NYQ", region="US")])

    assert stocked._counts() == (1, 0)


def test_the_store_says_once_that_its_file_was_recreated(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    assert stocked._take_recreated() is False
    _delete_cache(tmp_path / "cache" / "screener.db")
    stocked._counts()

    assert stocked._take_recreated() is True
    assert stocked._take_recreated() is False
