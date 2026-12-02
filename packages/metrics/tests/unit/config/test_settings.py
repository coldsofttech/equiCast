import importlib
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from equicast_metrics import config
from equicast_metrics.config import settings

TOML = """
[growth]
cagr_years = [1, 4]

[pressure]
years = 3

[risk]
trading_days_per_year = 365
"""


@pytest.fixture
def reload_with(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[str], None]]:
    """Reload settings as if figures.metrics.toml held the given text, and put the real one back after."""

    def reload(text: str) -> None:
        monkeypatch.setattr(Path, "read_text", lambda *_, **__: text)
        importlib.reload(settings)

    yield reload
    monkeypatch.undo()
    importlib.reload(settings)


def test_values_come_from_each_group(reload_with: Callable[[str], None]) -> None:
    reload_with(TOML)

    assert settings.CAGR_YEARS == (1, 4)
    assert settings.PRESSURE_YEARS == 3
    assert settings.TRADING_DAYS_PER_YEAR == 365


def test_cagr_years_is_a_tuple(reload_with: Callable[[str], None]) -> None:
    reload_with(TOML)

    assert isinstance(settings.CAGR_YEARS, tuple)


@pytest.mark.parametrize("group", ["growth", "pressure", "risk"])
def test_a_missing_group_is_an_error(group: str, reload_with: Callable[[str], None]) -> None:
    text = TOML.replace(f"[{group}]", f"[other_{group}]")

    with pytest.raises(KeyError):
        reload_with(text)


def test_a_missing_value_is_an_error(reload_with: Callable[[str], None]) -> None:
    with pytest.raises(KeyError):
        reload_with(TOML.replace("years = 3", ""))


def test_the_package_re_exports_the_settings() -> None:
    assert config.CAGR_YEARS == settings.CAGR_YEARS
    assert config.PRESSURE_YEARS == settings.PRESSURE_YEARS
    assert config.TRADING_DAYS_PER_YEAR == settings.TRADING_DAYS_PER_YEAR


def test_all_lists_the_re_exports() -> None:
    assert sorted(config.__all__) == ["CAGR_YEARS", "PRESSURE_YEARS", "TRADING_DAYS_PER_YEAR"]
