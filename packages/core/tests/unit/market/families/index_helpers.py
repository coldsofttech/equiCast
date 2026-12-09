"""Helpers shared by the index tests."""

from collections.abc import Iterator
from typing import Any

import pytest

from equicast.market._families.index import set_extra


@pytest.fixture(autouse=True)
def _clean_state() -> Iterator[None]:
    """Start and end every test with no extras and no cached merge."""
    set_extra([])
    yield
    set_extra([])


def _info(long_name: str | None = None, short_name: str | None = None) -> dict[str, Any]:
    return {"quoteType": "INDEX", "longName": long_name, "shortName": short_name}
