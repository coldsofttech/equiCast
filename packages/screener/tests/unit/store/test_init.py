import pytest

from equicast_screener import _store
from equicast_screener._store._store import ScreenerStore


def test_package_exposes_the_store_lazily() -> None:
    assert _store.ScreenerStore is ScreenerStore
    assert _store.__all__ == ["ScreenerStore"]


def test_package_rejects_unknown_attributes() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        _store.missing  # noqa: B018
