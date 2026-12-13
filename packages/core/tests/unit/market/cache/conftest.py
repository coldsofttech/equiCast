from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast.market._cache import CachedProvider

from .fakes import FakeProvider


@pytest.fixture
def vendor() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def cached(vendor: FakeProvider, tmp_path: Path) -> Iterator[CachedProvider]:
    provider = CachedProvider(vendor, tmp_path / "cache")
    yield provider
    provider._cache._close()
