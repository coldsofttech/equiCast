"""The shared market database: vendor data keyed by symbol, common to every user."""

import typing as _typing

if _typing.TYPE_CHECKING:
    from equicast.market._db._database import _MarketDatabase

__all__ = ["_MarketDatabase"]


def __getattr__(name: str) -> _typing.Any:
    if name == "_MarketDatabase":
        from equicast.market._db._database import _MarketDatabase

        return _MarketDatabase
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
