import sys
import types
from collections.abc import Callable
from typing import Any, ClassVar

import pytest

QUERY1 = "https://query1.finance.yahoo.com"


class FakeYfData:
    """Replaces ``yfinance.data.YfData``: answers come from ``script``, one per call."""

    script: ClassVar[list[Any]] = []
    calls: ClassVar[list[tuple[str, dict[str, Any] | None]]] = []

    def get_raw_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        type(self).calls.append((url, params))
        item = type(self).script.pop(0) if type(self).script else {}
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def yf_data(monkeypatch: pytest.MonkeyPatch) -> type[FakeYfData]:
    """Install fake ``yfinance.const`` and ``yfinance.data`` modules and return the fake client."""
    FakeYfData.script = []
    FakeYfData.calls = []
    root = types.ModuleType("yfinance")
    const = types.ModuleType("yfinance.const")
    const._QUERY1_URL_ = QUERY1  # type: ignore[attr-defined]
    data = types.ModuleType("yfinance.data")
    data.YfData = FakeYfData  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", root)
    monkeypatch.setitem(sys.modules, "yfinance.const", const)
    monkeypatch.setitem(sys.modules, "yfinance.data", data)
    return FakeYfData


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Skip real waiting and record the pauses."""
    recorded: list[float] = []
    monkeypatch.setattr("time.sleep", recorded.append)
    return recorded


Script = Callable[..., None]
