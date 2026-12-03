from pathlib import Path

from equicast_desktop import __version__
from equicast_desktop import settings as app_settings
from equicast_desktop.config import settings


def test_values_come_from_the_config_file() -> None:
    table = settings()

    assert table["title"] == app_settings.TITLE
    assert table["app_id"] == app_settings.APP_ID
    assert table["dev_url"] == app_settings.DEV_URL
    assert table["dev_command"] == app_settings.DEV_COMMAND
    assert table["loading"] == app_settings.LOADING


def test_version_comes_from_the_package() -> None:
    assert __version__ == app_settings.VERSION


def test_directories_sit_beside_the_package() -> None:
    assert app_settings.UI_DIR == app_settings.PACKAGE_DIR / "ui"
    assert app_settings.ASSETS_DIR == app_settings.PACKAGE_DIR / "assets"


def test_front_end_is_served_from_assets_only_when_it_ships_there() -> None:
    expected = "assets" if app_settings.ASSETS_DIR.is_dir() else "ui/dist"

    assert expected == app_settings.ASSETS_PATH


def test_icon_is_looked_up_in_the_front_end_build() -> None:
    assert app_settings.ICON == app_settings.PACKAGE_DIR / app_settings.ASSETS_PATH / "icon.png"
    assert isinstance(app_settings.ICON, Path)
