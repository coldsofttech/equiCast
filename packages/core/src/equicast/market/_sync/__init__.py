"""The background job that keeps the market database up to date."""

import typing as _typing

if _typing.TYPE_CHECKING:
    from equicast.market._sync._status import MarketSyncStatus
    from equicast.market._sync._sync import MarketSync

__all__ = ["MarketSync", "MarketSyncStatus"]

_MODULES = {"MarketSync": "_sync", "MarketSyncStatus": "_status"}


def __getattr__(name: str) -> _typing.Any:
    if name in _MODULES:
        import importlib

        return getattr(importlib.import_module(f"{__name__}.{_MODULES[name]}"), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
