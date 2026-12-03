import pytest

import equicast_desktop.config as config
from equicast_desktop.config.config import CONFIG_FILE, settings


def test_settings_are_read_from_the_shipped_file() -> None:
    assert CONFIG_FILE.is_file()
    table = settings()

    assert table["title"] == "equiCast"
    assert table["loading"]["theme"] == "dark"


def test_settings_are_read_once() -> None:
    assert settings() is settings()


def test_settings_are_available_from_the_package() -> None:
    assert config.settings is settings


def test_unknown_names_are_an_attribute_error() -> None:
    with pytest.raises(AttributeError, match="nothing"):
        config.nothing  # noqa: B018 - the access itself is what is tested
