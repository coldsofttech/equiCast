"""A request that failed for good is not sent again for a while."""

import pytest

from equicast.errors import MarketDataError
from equicast.market._settings import _FAILURE_MEMORY_SECONDS, _MAX_RETRIES

from .clock import Clock
from .test_pacing import Host

pytestmark = pytest.mark.usefixtures("clock")


def test_a_symbol_that_failed_for_good_is_not_asked_about_again(clock: Clock) -> None:
    host = Host([MarketDataError("gone")] * (_MAX_RETRIES + 1) + ["price"])
    with pytest.raises(MarketDataError):
        host.fetch("RNO.L")
    asked = host.calls
    with pytest.raises(MarketDataError):
        host.fetch("RNO.L")
    assert host.calls == asked


def test_other_symbols_are_still_asked_about(clock: Clock) -> None:
    host = Host([MarketDataError("gone")] * (_MAX_RETRIES + 1) + ["price"])
    with pytest.raises(MarketDataError):
        host.fetch("RNO.L")
    assert host.fetch("AAPL") == "price:AAPL:0"


def test_the_symbol_is_asked_about_again_once_the_memory_expires(clock: Clock) -> None:
    host = Host([MarketDataError("gone")] * (_MAX_RETRIES + 1) + ["price"])
    with pytest.raises(MarketDataError):
        host.fetch("RNO.L")
    clock.now += _FAILURE_MEMORY_SECONDS + 1
    assert host.fetch("RNO.L") == "price:RNO.L:0"
