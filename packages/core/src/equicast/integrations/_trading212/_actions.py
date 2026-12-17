"""How a Trading 212 History row is classified by its ``Action``."""

from __future__ import annotations


def side(action: str) -> str | None:
    """Return ``"BUY"`` or ``"SELL"`` for a trade action, else ``None``."""
    from equicast.integrations._config import _load

    actions = _load()["trading212"]["actions"]
    key = action.strip().lower()
    if key in actions["buys"]:
        return "BUY"
    if key in actions["sells"]:
        return "SELL"
    return None


def is_corporate_action(action: str) -> bool:
    """Return whether an action can change a share count, such as a split or a spin-off.

    A currency conversion is not one: it moves cash, not shares.
    """
    from equicast.integrations._config import _load

    actions = _load()["trading212"]["actions"]
    key = action.strip().lower()
    if key.startswith(tuple(actions["cash_prefixes"])):
        return False
    return any(word in key for word in actions["corporate_words"])
