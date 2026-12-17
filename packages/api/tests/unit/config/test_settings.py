"""Tests for the settings read from the ``*.api.toml`` files."""

import tomllib
from pathlib import Path

import pytest

from equicast_api._config import _settings as settings

CONFIG_DIR = Path(settings.__file__).parent


def read(name: str) -> dict[str, object]:
    table: dict[str, object] = tomllib.loads(
        (CONFIG_DIR / f"{name}.api.toml").read_text(encoding="utf-8")
    )[name]
    return table


def test_every_toml_file_has_a_table_named_after_it() -> None:
    names = {path.name.removesuffix(".api.toml") for path in CONFIG_DIR.glob("*.api.toml")}
    assert names == {"live", "logging", "market", "screener", "security"}
    assert all(read(name) for name in names)


def test_the_live_price_timing() -> None:
    assert (settings.IDLE_SECONDS, settings.TICK_SECONDS) == (900, 5.0)


def test_the_history_prefetch_settings() -> None:
    assert (settings.PREFETCH_WORKERS, settings.PREFETCH_RECHECK_SECONDS) == (8, 900)


def test_the_logging_settings() -> None:
    assert settings.REQUEST_ID_HEADER == "X-Request-ID"
    assert (settings.RATE_WINDOW_SECONDS, settings.RATE_LIMIT) == (60, 60)


def test_the_log_entry_limits() -> None:
    assert (settings.MAX_MESSAGE, settings.MAX_STACK, settings.MAX_SOURCE) == (2_000, 8_000, 200)


def test_the_security_settings() -> None:
    assert settings.DOCS_PREFIXES == ("/docs", "/redoc")
    assert "frame-ancestors 'none'" in settings.API_CSP
    assert settings.HSTS.startswith("max-age=")


def test_the_market_settings() -> None:
    assert settings.SHUTDOWN_WAIT_SECONDS == 10


def test_the_instrument_types_and_sort_fields_become_enums() -> None:
    from equicast.screener import INSTRUMENT_TYPES, SORT_FIELDS

    assert tuple(member.value for member in settings.InstrumentType) == INSTRUMENT_TYPES
    assert tuple(member.value for member in settings.ScreenerSort) == SORT_FIELDS
    assert settings.InstrumentType("ETF") is settings.InstrumentType.ETF  # type: ignore[attr-defined]


def test_an_unknown_sort_field_is_refused() -> None:
    with pytest.raises(ValueError, match="colour"):
        settings.ScreenerSort("colour")
