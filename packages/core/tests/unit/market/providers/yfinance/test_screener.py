from typing import Any

import pytest

from equicast.market.providers.yfinance import _bulk as bulk
from equicast.market.providers.yfinance._screener import _ScreenerLookups


@pytest.mark.parametrize(
    ("method", "loader", "args", "forwarded"),
    [
        ("website", "_load_website", ("A",), ("A",)),
        ("fund_facts", "_load_fund_facts", ("A",), ("A",)),
        ("recent_history", "_load_recent_history", ("A",), ("A", 1)),
        ("recent_history", "_load_recent_history", ("A", 3), ("A", 3)),
    ],
)
def test_each_lookup_returns_what_its_loader_gives(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    loader: str,
    args: tuple[Any, ...],
    forwarded: tuple[Any, ...],
) -> None:
    calls: list[tuple[Any, ...]] = []
    result = object()

    def fake(*given: Any) -> Any:
        calls.append(given)
        return result

    monkeypatch.setattr(bulk, loader, fake)
    assert getattr(_ScreenerLookups(), method)(*args) is result
    assert calls == [forwarded]
