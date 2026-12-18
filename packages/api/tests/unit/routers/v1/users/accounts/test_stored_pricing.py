"""An account's history is priced from the market database, with nothing fetched."""

from types import SimpleNamespace
from typing import Any

import pytest
from equicast.pies import Step

from equicast_api import _market_sync
from equicast_api._routers._v1._users._accounts._stored_pricing import _stored_priced

STEPS = {"AAPL": [Step("2026-01-02", 2, 20)], "NONE": [Step("2026-01-02", 1, 5)]}


def _valuer(quoted: dict[str, str]) -> Any:
    return SimpleNamespace(currency="GBP", warm=lambda symbols: None, quoted_currency=quoted.get)


@pytest.fixture
def closes(monkeypatch: pytest.MonkeyPatch) -> None:
    stored = {
        "AAPL": (["2026-01-02", "2026-01-03"], [100.0, 110.0]),
        "USDGBP=X": (["2026-01-02", "2026-01-03"], [0.8, 0.8]),
    }
    monkeypatch.setattr(
        _market_sync,
        "stored_closes",
        lambda symbols, interval=None: {s: stored[s] for s in symbols if s in stored},
    )


def test_a_symbol_with_stored_bars_and_rate_is_priced(closes: None) -> None:
    found, unpriced = _stored_priced(_valuer({"AAPL": "USD", "NONE": "USD"}), STEPS, None)
    assert found["AAPL"].closes == [100.0, 110.0]
    assert unpriced == 1


def test_a_symbol_without_a_stored_price_is_counted(closes: None) -> None:
    found, unpriced = _stored_priced(_valuer({}), STEPS, None)
    assert found == {}
    assert unpriced == 2


def test_a_missing_rate_leaves_the_symbol_unpriced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        _market_sync,
        "stored_closes",
        lambda symbols, interval=None: {"AAPL": (["2026-01-02"], [100.0])},
    )
    found, unpriced = _stored_priced(_valuer({"AAPL": "USD"}), {"AAPL": STEPS["AAPL"]}, None)
    assert found == {}
    assert unpriced == 1


def test_a_symbol_still_downloading_its_history_is_counted(
    closes: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_market_sync, "history_pending", lambda symbols: {"AAPL"})
    found, unpriced = _stored_priced(_valuer({"AAPL": "USD"}), {"AAPL": STEPS["AAPL"]}, None)
    assert "AAPL" in found  # its recent bars are still used
    assert unpriced == 1
    assert _stored_priced(_valuer({"AAPL": "USD"}), {"AAPL": STEPS["AAPL"]}, "1h")[1] == 0
