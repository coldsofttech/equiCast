import time
from pathlib import Path

from equicast.screener import ScreenerStore, ScreenerSync
from equicast.screener._sync import _settings
from equicast.screener._sync._helpers import _all_listings

from ..conftest import Clock, Vendor, _sync


def test_the_catalog_and_the_wall_clock_are_the_defaults(store: ScreenerStore) -> None:
    sync = ScreenerSync(store, Vendor())

    assert sync._listings is _all_listings
    assert sync._clock is time.time


def test_the_lookup_speed_is_unknown_until_enough_has_been_looked_up(
    store: ScreenerStore, clock: Clock
) -> None:
    sync = _sync(store, clock)

    assert sync.lookup_speed() is None
    sync._begin_profiles(100, 0)
    clock.now += 10
    for _ in range(_settings.MIN_MEASURED_LOOKUPS - 1):
        sync._advance()
    assert sync.lookup_speed() is None


def test_the_lookup_speed_is_measured_and_kept_when_the_refresh_ends(
    store: ScreenerStore, clock: Clock
) -> None:
    sync = _sync(store, clock)
    sync._begin_profiles(100, 0)
    clock.now += 10
    for _ in range(40):
        sync._advance()

    assert sync.lookup_speed() == 4.0
    sync._remember_speed()
    assert _sync(store, clock).lookup_speed() == 4.0


def test_a_refresh_halts_when_told_to_stop(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)
    store._ensure()
    assert sync._halted() is False

    sync.stop()

    assert sync._halted() is True


def test_a_refresh_halts_and_wakes_its_threads_when_the_file_is_recreated(
    store: ScreenerStore, clock: Clock, tmp_path: Path
) -> None:
    sync = _sync(store, clock)
    store._counts()
    (tmp_path / "screener.db").unlink()

    assert sync._halted() is True
    assert sync._stop.is_set()
