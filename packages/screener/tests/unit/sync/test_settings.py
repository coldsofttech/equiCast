import pytest

from equicast_screener.config import settings as config_settings
from equicast_screener.sync import settings


def test_values_come_from_the_config() -> None:
    table = config_settings()

    assert table["refresh"]["batch_size"] == settings.BATCH_SIZE
    assert table["refresh"]["default_mode"] == settings.DEFAULT_MODE
    assert table["refresh"]["default_threads"] == settings.DEFAULT_THREADS
    assert table["freshness"]["row_fresh_hours"] == settings.ROW_FRESH_HOURS
    assert table["freshness"]["retry_unknown_days"] == settings.RETRY_UNKNOWN_DAYS
    assert table["freshness"]["fundamentals_fresh_days"] == settings.FUNDAMENTALS_FRESH_DAYS
    assert table["freshness"]["cagr_fresh_days"] == settings.CAGR_FRESH_DAYS
    assert table["freshness"]["profile_fresh_days"] == settings.PROFILE_FRESH_DAYS
    assert table["lookup"]["max_failures"] == settings.MAX_LOOKUP_FAILURES
    assert table["lookup"]["chunk"] == settings.LOOKUP_CHUNK
    assert table["query"]["max_page_size"] == settings.MAX_PAGE_SIZE
    assert table["query"]["max_offset"] == settings.MAX_OFFSET
    assert table["market_cap"]["max_usd"] == settings.MAX_MARKET_CAP_USD


def test_modes_are_the_automatic_ones_plus_manual() -> None:
    assert set(settings.MODE_DAYS) == {"daily", "weekly"}
    assert settings.REFRESH_MODES == ("daily", "weekly", "manual")
    assert settings.DEFAULT_MODE in settings.REFRESH_MODES


def test_mode_days_come_from_the_config() -> None:
    refresh = config_settings()["refresh"]

    assert {"daily": refresh["daily_days"], "weekly": refresh["weekly_days"]} == settings.MODE_DAYS


def test_time_constants() -> None:
    assert settings.HOUR == 3600
    assert settings.DAY == 24 * 3600


def test_rate_limit_waits_grow() -> None:
    waits = settings.RATE_LIMIT_WAITS

    assert list(waits) == sorted(waits)
    assert waits[0] < waits[-1]


def test_values_are_cached_on_the_module_once_read() -> None:
    value = settings.BATCH_SIZE

    assert vars(settings)["BATCH_SIZE"] == value
    assert "MAX_OFFSET" in vars(settings)  # the whole table is loaded together


def test_unknown_attributes_are_rejected() -> None:
    with pytest.raises(AttributeError, match="no attribute 'MISSING'"):
        settings.MISSING  # noqa: B018
