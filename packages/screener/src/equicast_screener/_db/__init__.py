"""The Screener's SQLite database: its file, tables and migrations."""

import typing as _typing

if _typing.TYPE_CHECKING:
    from equicast_screener._db._database import _ScreenerDatabase

__all__ = ["_ScreenerDatabase"]


def __getattr__(name: str) -> _typing.Any:
    if name == "_ScreenerDatabase":
        from equicast_screener._db._database import _ScreenerDatabase

        return _ScreenerDatabase
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
