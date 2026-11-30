import pytest

from equicast_screener import store
from equicast_screener.store.store import ScreenerStore


def test_package_exposes_the_store_lazily() -> None:
    assert store.ScreenerStore is ScreenerStore
    assert store.__all__ == ["ScreenerStore"]


def test_package_rejects_unknown_attributes() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        store.missing  # noqa: B018
