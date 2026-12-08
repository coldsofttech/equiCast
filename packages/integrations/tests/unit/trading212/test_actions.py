import pytest

from equicast_integrations._trading212 import _actions


@pytest.mark.parametrize(
    ("action", "side"),
    [
        ("Market buy", "BUY"),
        ("Limit buy", "BUY"),
        ("Stop buy", "BUY"),
        ("Stop limit buy", "BUY"),
        ("Market sell", "SELL"),
        ("Limit sell", "SELL"),
        ("Stop sell", "SELL"),
        ("Stop limit sell", "SELL"),
    ],
)
def test_every_order_type_is_a_trade(action: str, side: str) -> None:
    assert _actions.side(action) == side


@pytest.mark.parametrize(
    "action",
    ["Stock split close", "Spin-off", "Acquisition", "Merger", "Stock distribution"],
)
def test_corporate_actions_are_flagged(action: str) -> None:
    assert _actions.is_corporate_action(action)


@pytest.mark.parametrize("action", ["Currency conversion", "Deposit", "Market buy"])
def test_cash_and_trade_actions_are_not_corporate_actions(action: str) -> None:
    assert not _actions.is_corporate_action(action)
