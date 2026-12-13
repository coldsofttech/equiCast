"""Keep the webview's own Downloads popup off the window.

pywebview asks where to save each download but does not mark it as handled, so WebView2 also shows
its popup. Cornea has no setting for it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable


def _hide_download_popup() -> None:
    """Make pywebview mark downloads as handled. Call it before the window is created."""
    try:
        from webview.platforms.edgechromium import EdgeChrome
    except Exception:  # No pywebview or .NET: there is no window to fix, and Cornea reports why.
        import logging

        logging.getLogger(__name__).debug("Downloads popup left as is", exc_info=True)
        return

    original: Callable[[Any, Any, Any], None] = EdgeChrome.on_download_starting
    if getattr(original, "_hides_popup", False):
        return

    def on_download_starting(self: Any, sender: Any, args: Any) -> None:
        args.Handled = True
        original(self, sender, args)

    on_download_starting._hides_popup = True  # type: ignore[attr-defined]
    EdgeChrome.on_download_starting = on_download_starting  # type: ignore[method-assign, unused-ignore]
