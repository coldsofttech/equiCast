from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast_screener import _config
from equicast_screener._config import _config as config_module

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


@pytest.fixture(autouse=True)
def _fresh_cache() -> Iterator[None]:
    config_module._settings.cache_clear()
    yield
    config_module._settings.cache_clear()


def test_settings_reads_the_shipped_groups() -> None:
    assert set(config_module._settings()) == GROUPS


def test_settings_is_read_once() -> None:
    assert config_module._settings() is config_module._settings()


def test_settings_reads_the_config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "screener.toml"
    file.write_text("[refresh]\nbatch_size = 5\n", encoding="utf-8")
    monkeypatch.setattr(config_module, "_CONFIG_FILE", file)

    assert config_module._settings() == {"refresh": {"batch_size": 5}}


def test_config_file_ships_beside_the_module() -> None:
    assert config_module._CONFIG_FILE.parent == Path(config_module.__file__).parent
    assert config_module._CONFIG_FILE.is_file()


def test_package_exposes_settings_lazily() -> None:
    assert _config._settings is config_module._settings
    assert _config.__all__ == ["_settings"]


def test_package_rejects_unknown_attributes() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        _config.missing  # noqa: B018
