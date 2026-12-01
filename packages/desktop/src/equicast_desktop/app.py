"""Wire Cornea Shell to ``equicast_api`` and ``equicast``. It holds no business logic.

Cornea serves the built frontend, gates every mounted router behind its session cookie and
registers the native actions. It never prints or exits; the CLI shows errors and picks exit codes.
"""

import os
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter

from equicast_api.config import AuthMode, get_settings
from equicast_api.routers import v1
from equicast_desktop import __version__

if TYPE_CHECKING:
    from cornea import Shell

PACKAGE_DIR = Path(__file__).parent
UI_DIR = PACKAGE_DIR / "ui"
# The compiled build ships the built front end in assets/ beside the binary; a source checkout has
# it in ui/dist.
ASSETS_DIR = PACKAGE_DIR / "assets"
ASSETS_PATH = "assets" if ASSETS_DIR.is_dir() else "ui/dist"
DEV_URL = "http://localhost:5173"
DEV_COMMAND = "npm run dev"
APP_ID = "com.example.app"
TITLE = "equiCast"
VERSION = __version__
# Window and taskbar icon: public/icon.png is copied into dist by the build. Replace it with yours.
ICON = PACKAGE_DIR / ASSETS_PATH / "icon.png"


class UiUnavailableError(RuntimeError):
    """Raised when the window cannot be used on this system."""


def api_router() -> APIRouter:
    """Return the ``equicast_api`` routes as Cornea mounts them: ``/api/v1/...``.

    Cornea adds the ``/api`` prefix itself and its session gate has already authenticated the
    request, so the standalone API key check is switched off for this process.
    """
    os.environ["EXAMPLE_API_AUTH_MODE"] = AuthMode.NONE
    get_settings.cache_clear()
    router = APIRouter(prefix="/v1")
    router.include_router(v1.router)
    return router


def app_info() -> dict[str, str]:
    """Native action ``app_info``: what the page may ask the app about itself."""
    return {"name": TITLE, "version": VERSION}


def build_shell(*, dev: bool = False, window: bool = True) -> "Shell":
    """Build the Cornea shell.

    Args:
        dev: Start Vite (``npm run dev``) and show it through Cornea for hot reload.
        window: Open a native window. ``False`` only serves, so a browser can be used.

    Raises:
        UiUnavailableError: If the UI needs Windows, or Cornea is not installed.
    """
    if sys.platform != "win32":
        raise UiUnavailableError("The UI needs Windows. The CLI and API work on every system.")
    try:
        from cornea import DEV_CSP, App, Loading, Process, Security, Shell, Static, Window
    except ImportError as exc:
        raise UiUnavailableError("The UI needs the 'cornea-shell' package.") from exc

    source: Any
    security = Security()
    if dev:
        source = Process(DEV_COMMAND, url=DEV_URL, cwd=UI_DIR, mode="proxy")
        security = Security(csp=DEV_CSP)
    else:
        # Cornea cannot look inside a compiled package, so the compiled build gets the folder.
        source = (
            Static(ASSETS_DIR)
            if ASSETS_DIR.is_dir()
            else Static(package="equicast_desktop", package_path=ASSETS_PATH)
        )

    shell = Shell(
        source,
        routers=[api_router()],
        security=security,
        window=(
            Window(title=TITLE, size=(1024, 768), icon=ICON if ICON.is_file() else None)
            if window
            else None
        ),
        identity=App(id=APP_ID),
        loading=Loading(
            title=TITLE,
            subtitle="Getting things ready",
            theme="dark",
            background="#0b0e14",
            min_display=5,
        ),
    )
    shell.action("app_info")(app_info)
    return shell


def _refresh_community_isins() -> None:
    """Fetch the community lists, then refresh the Screener's data if it is due, in the background.

    The app works from the cached or shipped lists meanwhile.
    """
    from equicast import CommunityFundFamilies, CommunityIndexProviders, CommunityTickers
    from equicast_api.routers.v1.market.common import get_screener_sync
    from equicast_api.routers.v1.users.isin import get_isin_store

    families = CommunityFundFamilies()
    families.apply()
    providers = CommunityIndexProviders()
    providers.apply()
    tickers = CommunityTickers()
    tickers.apply()
    get_isin_store().refresh_community()
    families.refresh_and_apply()
    providers.refresh_and_apply()
    tickers.refresh_and_apply()
    # With the community's tickers in, refresh the Screener's data if its refresh mode says it is due.
    get_screener_sync().start_if_due()


def run_ui(
    *, dev: bool = False, window: bool = True, on_ready: Callable[[str], None] | None = None
) -> None:
    """Build the shell and run it until the window closes (or, without a window, until stopped).

    Args:
        dev: See ``build_shell``.
        window: See ``build_shell``.
        on_ready: Called once with a JSON line holding the address, which carries the one-time
            start-up token. Use it to show the address when there is no window.

    Raises:
        UiUnavailableError: If the UI needs Windows, or Cornea is not installed.
    """
    from equicast_api.logs import start_logging

    start_logging()
    shell = build_shell(dev=dev, window=window)
    threading.Thread(target=_refresh_community_isins, daemon=True).start()
    if on_ready is None:
        shell.run()
        return
    from cornea import ready_line

    shell.run(on_ready=lambda ready: on_ready(ready_line(ready)))
