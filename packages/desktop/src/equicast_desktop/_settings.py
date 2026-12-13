"""The desktop app's paths and identity, from ``_config/app.desktop.toml``."""

from pathlib import Path

from equicast_desktop._config._loader import _load_config

_PACKAGE_DIR = Path(__file__).parent
_CONFIG = _load_config()
_GENERAL = _CONFIG["general"]
_UI_DIR = _PACKAGE_DIR / _GENERAL["ui_dir"]
_ASSETS_DIR = _PACKAGE_DIR / _GENERAL["assets_dir"]
_ASSETS_PATH = _GENERAL["assets_dir"] if _ASSETS_DIR.is_dir() else _GENERAL["dist_dir"]
_DEV_URL = _GENERAL["dev_url"]
_DEV_COMMAND = _GENERAL["dev_command"]
_APP_ID = _GENERAL["app_id"]
_TITLE = _GENERAL["title"]
_ICON = _PACKAGE_DIR / _ASSETS_PATH / _GENERAL["icon_file"]
_LOADING = _CONFIG["loading"]
_WINDOW_SIZE = (_CONFIG["window"]["width"], _CONFIG["window"]["height"])
