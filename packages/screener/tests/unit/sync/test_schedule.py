import pytest

from equicast_screener import ScreenerStore
from equicast_screener.errors import InvalidRefreshModeError, InvalidThreadsError
from equicast_screener.sync.helpers import max_threads
from equicast_screener.sync.schedule import Schedule
from equicast_screener.sync.settings import DAY, DEFAULT_MODE, MODE_DAYS, REFRESH_MODES

from .conftest import NOON, Clock, stock


@pytest.fixture
def schedule(store: ScreenerStore, clock: Clock) -> Schedule:
    return Schedule(store, clock)


def test_the_default_mode_applies_until_one_is_chosen(schedule: Schedule) -> None:
    assert schedule.refresh_mode == DEFAULT_MODE


@pytest.mark.parametrize("mode", REFRESH_MODES)
def test_every_mode_can_be_chosen(schedule: Schedule, mode: str) -> None:
    schedule.set_refresh_mode(mode)

    assert schedule.refresh_mode == mode


def test_an_unknown_mode_is_rejected(schedule: Schedule) -> None:
    with pytest.raises(InvalidRefreshModeError, match="refresh mode must be one of"):
        schedule.set_refresh_mode("hourly")


def test_an_unknown_stored_mode_falls_back_to_the_default(
    schedule: Schedule, store: ScreenerStore
) -> None:
    store.set_meta("refresh_mode", "hourly")

    assert schedule.refresh_mode == DEFAULT_MODE


def test_threads_default_to_none_at_once(schedule: Schedule) -> None:
    assert schedule.threads == 0


def test_threads_can_be_chosen(schedule: Schedule) -> None:
    schedule.set_threads(max_threads())

    assert schedule.threads == max_threads()


@pytest.mark.parametrize("count", [-1, max_threads() + 1])
def test_threads_out_of_range_are_rejected(schedule: Schedule, count: int) -> None:
    with pytest.raises(InvalidThreadsError, match="threads must be between"):
        schedule.set_threads(count)


def test_stored_threads_are_capped_at_the_processors(
    schedule: Schedule, store: ScreenerStore
) -> None:
    store.set_meta("threads", str(max_threads() + 50))

    assert schedule.threads == max_threads()


def test_unreadable_stored_threads_fall_back_to_the_default(
    schedule: Schedule, store: ScreenerStore
) -> None:
    store.set_meta("threads", "many")

    assert schedule.threads == 0


def test_last_completed_is_unknown_until_a_refresh_finishes(schedule: Schedule) -> None:
    assert schedule.last_completed() is None


def test_mark_completed_notes_the_time(schedule: Schedule) -> None:
    schedule.mark_completed()

    assert schedule.last_completed() == NOON


def test_manual_mode_is_never_due(schedule: Schedule) -> None:
    schedule.set_refresh_mode("manual")

    assert schedule.is_due() is False


def test_a_refresh_is_due_when_none_has_finished(schedule: Schedule) -> None:
    schedule.set_refresh_mode("daily")

    assert schedule.is_due() is True


def test_daily_is_due_on_a_new_day_only(
    schedule: Schedule, store: ScreenerStore, clock: Clock
) -> None:
    schedule.set_refresh_mode("daily")
    store.set_meta("last_completed", str(NOON - 3600))
    assert schedule.is_due() is False

    store.set_meta("last_completed", str(NOON - DAY))
    assert schedule.is_due() is True


def test_weekly_is_due_after_a_week(schedule: Schedule, store: ScreenerStore) -> None:
    schedule.set_refresh_mode("weekly")
    days = MODE_DAYS["weekly"]

    store.set_meta("last_completed", str(NOON - (days - 1) * DAY))
    assert schedule.is_due() is False

    store.set_meta("last_completed", str(NOON - days * DAY))
    assert schedule.is_due() is True


def test_pending_lookups_make_a_refresh_due_only_when_lookups_are_configured(
    store: ScreenerStore, clock: Clock
) -> None:
    stock(store, "AAPL")
    store.set_meta("last_completed", str(NOON - 60))

    assert Schedule(store, clock, has_lookups=False).is_due() is False
    assert Schedule(store, clock, has_lookups=True).is_due() is True
