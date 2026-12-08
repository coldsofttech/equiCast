import pytest

from equicast_screener._config import _settings as config_settings
from equicast_screener._sync import _settings


def test_values_come_from_the_config() -> None:
    table = config_settings()

    assert table["refresh"]["batch_size"] == _settings.BATCH_SIZE
    assert table["refresh"]["default_mode"] == _settings.DEFAULT_MODE
    assert table["refresh"]["default_threads"] == _settings.DEFAULT_THREADS
    assert table["freshness"]["row_fresh_hours"] == _settings.ROW_FRESH_HOURS
    assert table["freshness"]["retry_unknown_days"] == _settings.RETRY_UNKNOWN_DAYS
    assert table["freshness"]["fundamentals_fresh_days"] == _settings.FUNDAMENTALS_FRESH_DAYS
    assert table["freshness"]["cagr_fresh_days"] == _settings.CAGR_FRESH_DAYS
    assert table["freshness"]["profile_fresh_days"] == _settings.PROFILE_FRESH_DAYS
    assert table["lookup"]["max_failures"] == _settings.MAX_LOOKUP_FAILURES
    assert table["lookup"]["chunk"] == _settings.LOOKUP_CHUNK
    assert table["query"]["max_page_size"] == _settings.MAX_PAGE_SIZE
    assert table["query"]["max_offset"] == _settings.MAX_OFFSET
    assert table["market_cap"]["max_usd"] == _settings.MAX_MARKET_CAP_USD


def test_modes_are_the_automatic_ones_plus_manual() -> None:
    assert set(_settings.MODE_DAYS) == {"daily", "weekly"}
    assert _settings.REFRESH_MODES == ("daily", "weekly", "manual")
    assert _settings.DEFAULT_MODE in _settings.REFRESH_MODES


def test_mode_days_come_from_the_config() -> None:
    refresh = config_settings()["refresh"]

    assert {"daily": refresh["daily_days"], "weekly": refresh["weekly_days"]} == _settings.MODE_DAYS


def test_time_constants() -> None:
    assert _settings._HOUR == 3600
    assert _settings._DAY == 24 * 3600


def test_rate_limit_waits_grow() -> None:
    waits = _settings._RATE_LIMIT_WAITS

    assert list(waits) == sorted(waits)
    assert waits[0] < waits[-1]


def test_values_are_cached_on_the_module_once_read() -> None:
    value = _settings.BATCH_SIZE

    assert vars(_settings)["BATCH_SIZE"] == value
    assert "MAX_OFFSET" in vars(_settings)  # the whole table is loaded together


def test_unknown_attributes_are_rejected() -> None:
    with pytest.raises(AttributeError, match="no attribute 'MISSING'"):
        _settings.MISSING  # noqa: B018
