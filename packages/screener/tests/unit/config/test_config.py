from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast_screener import config
from equicast_screener.config import config as config_module

GROUPS = {"refresh", "download", "freshness", "lookup", "query", "market_cap", "profile", "scope"}


@pytest.fixture(autouse=True)
def _fresh_cache() -> Iterator[None]:
    config_module.settings.cache_clear()
    yield
    config_module.settings.cache_clear()


def test_settings_reads_the_shipped_groups() -> None:
    assert set(config_module.settings()) == GROUPS


def test_settings_is_read_once() -> None:
    assert config_module.settings() is config_module.settings()


def test_settings_reads_the_screener_table(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "screener.toml"
    file.write_text("[screener.refresh]\nbatch_size = 5\n", encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_FILE", file)

    assert config_module.settings() == {"refresh": {"batch_size": 5}}


def test_settings_requires_the_screener_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = tmp_path / "screener.toml"
    file.write_text("[other]\nx = 1\n", encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_FILE", file)

    with pytest.raises(KeyError):
        config_module.settings()


def test_config_file_ships_beside_the_module() -> None:
    assert config_module.CONFIG_FILE.parent == Path(config_module.__file__).parent
    assert config_module.CONFIG_FILE.is_file()


def test_package_exposes_settings_lazily() -> None:
    assert config.settings is config_module.settings
    assert config.__all__ == ["settings"]


def test_package_rejects_unknown_attributes() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        config.missing  # noqa: B018
