"""How long a check waits for the screen to catch up."""

from __future__ import annotations

import pytest

# Milliseconds. Several apps and browsers at once are much slower than one.
_TIMEOUT = 30_000


@pytest.fixture(scope="session", autouse=True)
def expect_timeout() -> None:
    from playwright.sync_api import expect

    expect.set_options(timeout=_TIMEOUT)
