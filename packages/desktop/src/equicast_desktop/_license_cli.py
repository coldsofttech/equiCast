"""Activate a license file from the command line, for installers. It prints nothing."""

from __future__ import annotations


def _activate_license(path: str) -> tuple[bool, str]:
    """Check the license file at ``path`` and install it if it unlocks an add-on.

    Args:
        path: The ``.eclic`` file.

    Returns:
        Whether it was activated, and a message to show. Nothing is saved when it was not.
    """
    from pathlib import Path

    from equicast import set_license

    from equicast_desktop._app import _use_installed_addons

    try:
        _use_installed_addons()
        set_license(Path(path).read_text(encoding="utf-8-sig").strip())
    except Exception as error:  # the caller only needs the reason
        return False, str(error) or type(error).__name__
    return True, "License activated."
