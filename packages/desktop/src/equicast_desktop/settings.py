"""The desktop app's paths and identity, from ``config/app.desktop.toml``."""

from pathlib import Path

from equicast_desktop import __version__
from equicast_desktop.config import settings

PACKAGE_DIR = Path(__file__).parent
_SETTINGS = settings()
UI_DIR = PACKAGE_DIR / _SETTINGS["ui_dir"]
ASSETS_DIR = PACKAGE_DIR / _SETTINGS["assets_dir"]
ASSETS_PATH = _SETTINGS["assets_dir"] if ASSETS_DIR.is_dir() else _SETTINGS["dist_dir"]
DEV_URL = _SETTINGS["dev_url"]
DEV_COMMAND = _SETTINGS["dev_command"]
APP_ID = _SETTINGS["app_id"]
TITLE = _SETTINGS["title"]
VERSION = __version__
ICON = PACKAGE_DIR / ASSETS_PATH / _SETTINGS["icon_file"]
LOADING = _SETTINGS["loading"]
