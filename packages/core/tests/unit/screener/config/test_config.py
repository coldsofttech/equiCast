import pytest

from equicast.screener import _config
from equicast.screener._config import _config as config_module

GROUPS = {
    "rate_limit",
    "database",
    "refresh",
    "download",
    "freshness",
    "lookup",
    "query",
    "market_cap",
    "profile",
    "scope",
}


def test_settings_reads_the_shipped_groups() -> None:
    assert set(config_module._settings()) == GROUPS


def test_settings_is_read_once() -> None:
    assert config_module._settings() is config_module._settings()


def test_package_exposes_settings_lazily() -> None:
    assert _config._settings is config_module._settings
    assert _config.__all__ == ["_settings"]


def test_package_rejects_unknown_attributes() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        _config.missing  # noqa: B018
