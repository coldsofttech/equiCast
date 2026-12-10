from pathlib import Path

from equicast_desktop import _settings
from equicast_desktop._config._loader import _load_config


def test_values_come_from_the_config_file() -> None:
    config = _load_config()
    general = config["general"]

    assert general["title"] == _settings._TITLE
    assert general["app_id"] == _settings._APP_ID
    assert general["dev_url"] == _settings._DEV_URL
    assert general["dev_command"] == _settings._DEV_COMMAND
    assert config["loading"] == _settings._LOADING
    assert (config["window"]["width"], config["window"]["height"]) == _settings._WINDOW_SIZE


def test_directories_sit_beside_the_package() -> None:
    assert _settings._UI_DIR == _settings._PACKAGE_DIR / "ui"
    assert _settings._ASSETS_DIR == _settings._PACKAGE_DIR / "assets"


def test_front_end_is_served_from_assets_only_when_it_ships_there() -> None:
    expected = "assets" if _settings._ASSETS_DIR.is_dir() else "ui/dist"

    assert expected == _settings._ASSETS_PATH


def test_icon_is_looked_up_in_the_front_end_build() -> None:
    assert _settings._ICON == _settings._PACKAGE_DIR / _settings._ASSETS_PATH / "equicast.ico"
    assert isinstance(_settings._ICON, Path)
