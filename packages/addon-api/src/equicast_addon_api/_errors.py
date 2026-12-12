"""The base errors every add-on error derives from."""

from __future__ import annotations


class AddonError(Exception):
    """Base of every add-on error. Takes a message and an optional hint for the user."""

    def __init__(self, message: str, hint: str = "") -> None:
        super().__init__(f"{message} {hint}".strip())
        self.message = message
        self.hint = hint


class AddonLicenseError(AddonError):
    """Raised when an add-on needs a licence that is missing or does not unlock it.

    An add-on's own licence error derives from both this and the add-on's own error.
    """
