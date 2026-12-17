from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from equicast import benchmark_available, benchmark_history
from equicast._addons import _loader as _addons

if TYPE_CHECKING:
    from collections.abc import Callable


class _Addon:
    def __init__(self, licensed: bool) -> None:
        self.licensed = licensed

    def require(self) -> None:
        if not self.licensed:
            raise RuntimeError("not licensed")

    def history(self, symbol: str, history: Callable[[str], str]) -> str:
        return history(symbol)


@pytest.mark.parametrize(
    ("addons", "allowed"),
    [({}, False), ({"benchmark": _Addon(False)}, False), ({"benchmark": _Addon(True)}, True)],
)
def test_index_history_needs_the_licensed_addon(
    monkeypatch: pytest.MonkeyPatch, addons: dict[str, _Addon], allowed: bool
) -> None:
    monkeypatch.setattr(_addons, "_load_addons", lambda: addons)

    assert benchmark_available() is allowed
    assert benchmark_history("^GSPC", str.lower) == ("^gspc" if allowed else None)
