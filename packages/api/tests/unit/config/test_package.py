import pytest

from equicast_api import _config as config
from equicast_api._config import _settings as settings


def test_every_exported_name_resolves() -> None:
    assert all(hasattr(config, name) for name in config.__all__)


def test_the_exports_are_sorted_and_unique() -> None:
    constants = [name for name in config.__all__ if name.isupper()]
    assert constants == sorted(constants)
    assert len(set(config.__all__)) == len(config.__all__)


def test_a_constant_is_the_value_from_the_settings_module() -> None:
    assert config.MAX_MESSAGE == settings.MAX_MESSAGE
    assert config.RATE_LIMIT == settings.RATE_LIMIT


def test_a_patched_constant_is_seen_through_the_package(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "IDLE_SECONDS", 1)
    assert config.IDLE_SECONDS == 1


def test_an_unknown_name_is_an_attribute_error() -> None:
    with pytest.raises(AttributeError, match="no attribute 'NOPE'"):
        config.NOPE  # noqa: B018
