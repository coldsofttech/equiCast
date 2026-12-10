"""Spacing out tests that make live calls."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator

# Seconds to wait after each test, as Yahoo limits requests that come too quickly.
_PAUSE_BETWEEN_TESTS = 5


@pytest.fixture
def pause_after_test() -> Iterator[None]:
    yield
    time.sleep(_PAUSE_BETWEEN_TESTS)
