"""Read, write and set aside the settings file."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast_addon_api._settings._permissions import _restrict
from equicast_addon_api._settings._retry import _retrying

if TYPE_CHECKING:
    from pathlib import Path


def _load(path: Path) -> dict[str, Any] | None:
    """Return the file's content, ``{}`` when it is missing or ``None`` when it is damaged.

    Raises ``OSError`` when the file is there but cannot be read, so a write never replaces it.
    """
    import json

    try:
        raw = _retrying(path.read_bytes)
    except FileNotFoundError:
        return {}
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _save(path: Path, data: dict[str, Any]) -> None:
    """Replace the file atomically with ``data``, so a crash never leaves it half written."""
    import json
    import os
    import tempfile
    from pathlib import Path

    text = json.dumps(data)
    descriptor, name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    temporary = Path(name)
    try:
        os.close(descriptor)
        _restrict(temporary)  # before the licence text is written to it
        temporary.write_text(text, encoding="utf-8")
        _retrying(lambda: os.replace(temporary, path))
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def _set_aside(path: Path) -> None:
    """Keep a damaged file as ``<name>.bak``, restricted like the settings file."""
    import os

    backup = path.with_name(f"{path.name}.bak")
    _retrying(lambda: os.replace(path, backup))
    _restrict(backup)
