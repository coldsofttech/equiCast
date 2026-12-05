"""Wire Cornea Shell to ``equicast_api`` and ``equicast``. It holds no business logic.

Cornea serves the built frontend, gates every mounted router behind its session cookie and
registers the native actions. It never prints or exits; the CLI shows errors and picks exit codes.
"""

from __future__ import annotations

import sys
import threading
from typing import TYPE_CHECKING, Any

from equicast_desktop.errors import UiUnavailableError
from equicast_desktop.settings import (
    APP_ID,
    ASSETS_DIR,
    ASSETS_PATH,
    DEV_COMMAND,
    DEV_URL,
    ICON,
    LOADING,
    TITLE,
    UI_DIR,
    VERSION,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from cornea import Shell


def app_info() -> dict[str, str]:
    """Native action ``app_info``: what the page may ask the app about itself."""
    return {"name": TITLE, "version": VERSION}


def build_shell(*, dev: bool = False, window: bool = True) -> Shell:
    """Build the Cornea shell.

    Args:
        dev: Start Vite (``npm run dev``) and show it through Cornea for hot reload.
        window: Open a native window. ``False`` only serves, so a browser can be used.

    Raises:
        UiUnavailableError: If the UI needs Windows, or Cornea is not installed.
    """
    if sys.platform != "win32":
        raise UiUnavailableError("The UI needs Windows. The CLI and API work on every system.")
    from equicast_desktop.api import api_router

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
        loading=Loading(title=TITLE, **LOADING),
    )
    shell.action("app_info")(app_info)
    return shell


def _refresh_community_isins() -> None:
    """Fetch the community lists, then refresh the Screener's data if it is due, in the background.

    The app works from the cached or shipped lists meanwhile.
    """
    from equicast import CommunityFundFamilies, CommunityIndexProviders, CommunityTickers

    from equicast_api.lifecycle import start_due_syncs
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
    # With the community's tickers in, refresh the Screener's data if its refresh mode says it is
    # due.
    start_due_syncs()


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
    from equicast_api.lifecycle import shutdown_screener
    from equicast_api.logs import start_logging

    start_logging()
    shell = build_shell(dev=dev, window=window)
    threading.Thread(target=_refresh_community_isins, daemon=True).start()
    try:
        if on_ready is None:
            shell.run()
            return
        from cornea import ready_line

        shell.run(on_ready=lambda ready: on_ready(ready_line(ready)))
    finally:
        shutdown_screener()
