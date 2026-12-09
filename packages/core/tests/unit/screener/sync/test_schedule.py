import pytest

from equicast.errors._screener import InvalidRefreshModeError, InvalidThreadsError
from equicast.screener import ScreenerStore
from equicast.screener._sync._helpers import _max_threads
from equicast.screener._sync._schedule import _Schedule
from equicast.screener._sync._settings import _DAY, DEFAULT_MODE, MODE_DAYS, REFRESH_MODES

from .conftest import NOON, Clock, stock


@pytest.fixture
def schedule(store: ScreenerStore, clock: Clock) -> _Schedule:
    return _Schedule(store, clock)


def test_the_default_mode_applies_until_one_is_chosen(schedule: _Schedule) -> None:
    assert schedule.refresh_mode == DEFAULT_MODE


@pytest.mark.parametrize("mode", REFRESH_MODES)
def test_every_mode_can_be_chosen(schedule: _Schedule, mode: str) -> None:
    schedule.set_refresh_mode(mode)

    assert schedule.refresh_mode == mode


def test_an_unknown_mode_is_rejected(schedule: _Schedule) -> None:
    with pytest.raises(InvalidRefreshModeError, match="refresh mode must be one of"):
        schedule.set_refresh_mode("hourly")


def test_an_unknown_stored_mode_falls_back_to_the_default(
    schedule: _Schedule, store: ScreenerStore
) -> None:
    store._set_meta("refresh_mode", "hourly")

    assert schedule.refresh_mode == DEFAULT_MODE


def test_threads_default_to_none_at_once(schedule: _Schedule) -> None:
    assert schedule.threads == 0


def test_threads_can_be_chosen(schedule: _Schedule) -> None:
    schedule.set_threads(_max_threads())

    assert schedule.threads == _max_threads()


@pytest.mark.parametrize("count", [-1, _max_threads() + 1])
def test_threads_out_of_range_are_rejected(schedule: _Schedule, count: int) -> None:
    with pytest.raises(InvalidThreadsError, match="threads must be between"):
        schedule.set_threads(count)


def test_stored_threads_are_capped_at_the_processors(
    schedule: _Schedule, store: ScreenerStore
) -> None:
    store._set_meta("threads", str(_max_threads() + 50))

    assert schedule.threads == _max_threads()


def test_unreadable_stored_threads_fall_back_to_the_default(
    schedule: _Schedule, store: ScreenerStore
) -> None:
    store._set_meta("threads", "many")

    assert schedule.threads == 0


def test_last_completed_is_unknown_until_a_refresh_finishes(schedule: _Schedule) -> None:
    assert schedule.last_completed() is None


def test_mark_completed_notes_the_time(schedule: _Schedule) -> None:
    schedule.mark_completed()

    assert schedule.last_completed() == NOON


def test_manual_mode_is_never_due(schedule: _Schedule) -> None:
    schedule.set_refresh_mode("manual")

    assert schedule.is_due() is False


def test_a_refresh_is_due_when_none_has_finished(schedule: _Schedule) -> None:
    schedule.set_refresh_mode("daily")

    assert schedule.is_due() is True


def test_daily_is_due_on_a_new_day_only(
    schedule: _Schedule, store: ScreenerStore, clock: Clock
) -> None:
    schedule.set_refresh_mode("daily")
    store._set_meta("last_completed", str(NOON - 3600))
    assert schedule.is_due() is False

    store._set_meta("last_completed", str(NOON - _DAY))
    assert schedule.is_due() is True


def test_weekly_is_due_after_a_week(schedule: _Schedule, store: ScreenerStore) -> None:
    schedule.set_refresh_mode("weekly")
    days = MODE_DAYS["weekly"]

    store._set_meta("last_completed", str(NOON - (days - 1) * _DAY))
    assert schedule.is_due() is False

    store._set_meta("last_completed", str(NOON - days * _DAY))
    assert schedule.is_due() is True


def test_pending_lookups_make_a_refresh_due_only_when_lookups_are_configured(
    store: ScreenerStore, clock: Clock
) -> None:
    stock(store, "AAPL")
    store._set_meta("last_completed", str(NOON - 60))

    assert _Schedule(store, clock, has_lookups=False).is_due() is False
    assert _Schedule(store, clock, has_lookups=True).is_due() is True
