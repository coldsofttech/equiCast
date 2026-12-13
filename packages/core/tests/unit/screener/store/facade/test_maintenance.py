from pathlib import Path

import pytest

from equicast.screener._models import Listing
from equicast.screener._store import ScreenerStore


def test_clear_forgets_the_securities_but_not_the_settings(stocked: ScreenerStore) -> None:
    stocked._set_meta("mode", "weekly")
    stocked._set_meta("last_completed", "1")

    stocked.clear()

    assert stocked._counts() == (0, 0)
    assert stocked._get_meta("mode") == "weekly"
    assert stocked._get_meta("last_completed") is None


def test_meta_round_trip(store: ScreenerStore) -> None:
    assert store._get_meta("mode") is None

    store._set_meta("mode", "daily")

    assert store._get_meta("mode") == "daily"


def test_clear_gives_the_space_back_to_the_disk(store: ScreenerStore, tmp_path: Path) -> None:
    store._sync_listings([Listing(f"S{n}", "x" * 200, "EQUITY") for n in range(3000)])
    store.checkpoint()
    path = tmp_path / "cache" / "screener.db"
    full = path.stat().st_size

    store.clear()

    assert path.stat().st_size < full / 2


def test_checkpoint_before_the_database_is_opened_does_nothing(
    store: ScreenerStore, tmp_path: Path
) -> None:
    store.checkpoint()

    assert not (tmp_path / "cache" / "screener.db").exists()


def test_a_failed_checkpoint_is_not_an_error(
    stocked: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError

    def busy() -> None:
        raise OperationalError("PRAGMA", {}, Exception("database is locked"))

    assert stocked._database is not None
    monkeypatch.setattr(stocked._database, "checkpoint", busy)

    stocked.checkpoint()


def _delete_cache(path: Path) -> None:
    for suffix in ("", "-wal", "-shm"):
        path.with_name(path.name + suffix).unlink(missing_ok=True)


def test_housekeeping_does_not_recreate_a_deleted_file(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    path = tmp_path / "cache" / "screener.db"
    stocked._counts()
    _delete_cache(path)

    stocked.checkpoint()

    assert not path.exists()
