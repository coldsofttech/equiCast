"""Reads and writes of the shared market database."""

import typing as _typing

if _typing.TYPE_CHECKING:
    from equicast.market._store._store import _MarketStore

__all__ = ["_MarketStore"]


def __getattr__(name: str) -> _typing.Any:
    if name == "_MarketStore":
        from equicast.market._store._store import _MarketStore

        return _MarketStore
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
