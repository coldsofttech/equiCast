"""Which currency pairs the sync keeps, so prices can be valued in each user's currency."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

_USD = "USD"


def _pairs(quoted: Iterable[str], bases: Iterable[str]) -> list[str]:
    """Return the pairs between each quoted currency and each user currency or US dollars.

    Both directions are kept (``GBPUSD=X`` and ``USDGBP=X``). The US dollar pairs are what the
    market cap bands are worked out from.
    """
    targets = {*bases, _USD}
    found = {
        pair
        for held in quoted
        for target in targets
        if held != target
        for pair in (f"{held}{target}=X", f"{target}{held}=X")
    }
    return sorted(found)
