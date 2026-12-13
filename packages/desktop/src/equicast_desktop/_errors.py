"""The errors the desktop app raises."""


class _UiUnavailableError(RuntimeError):
    """Raised when the window cannot be used on this system."""
