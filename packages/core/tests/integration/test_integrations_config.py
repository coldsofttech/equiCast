"""Every value in the .integrations.toml files works through the public readers."""

import io
import tomllib
from pathlib import Path
from typing import Any

import pytest

import equicast.integrations
from equicast.integrations import (
    ParseResult,
    TradeRow,
    parse_average_price_csv,
    parse_trading212,
)

CONFIG = Path(equicast.integrations.__file__).parent / "_config"


def _load(topic: str) -> dict[str, Any]:
    return tomllib.loads((CONFIG / f"{topic}.integrations.toml").read_text(encoding="utf-8"))


ACTIONS = _load("trading212")["actions"]
COLUMNS = _load("trading212")["columns"]
NAMES = COLUMNS["names"]


def _trading212(action: str, time_column: str = COLUMNS["time"][0]) -> ParseResult:
    cells = {
        "action": action,
        "ticker": "AAPL",
        "shares": "1",
        "price": "10",
        "currency": "USD",
        "exchange_rate": "1",
        "id": "A1",
    }
    header = ",".join([time_column, *(NAMES[key] for key in cells)])
    row = ",".join(["2023-01-05", *cells.values()])
    return parse_trading212(io.BytesIO(f"{header}\n{row}\n".encode()))


@pytest.mark.parametrize(
    ("action", "side"),
    [(a, "BUY") for a in ACTIONS["buys"]] + [(a, "SELL") for a in ACTIONS["sells"]],
)
def test_every_configured_order_type_is_read(action: str, side: str) -> None:
    (trade,) = _trading212(action).rows

    assert isinstance(trade, TradeRow)
    assert trade.side == side


@pytest.mark.parametrize("word", ACTIONS["corporate_words"])
def test_every_corporate_word_is_flagged(word: str) -> None:
    assert [a.action for a in _trading212(word).corporate_actions] == [word]


@pytest.mark.parametrize("prefix", ACTIONS["cash_prefixes"])
def test_every_cash_prefix_is_not_a_corporate_action(prefix: str) -> None:
    assert _trading212(prefix).corporate_actions == []


@pytest.mark.parametrize("column", COLUMNS["time"])
def test_every_time_column_is_accepted(column: str) -> None:
    assert len(_trading212(ACTIONS["buys"][0], column).rows) == 1


def test_every_required_column_has_a_name() -> None:
    assert set(COLUMNS["required"]) <= set(NAMES)


@pytest.mark.parametrize(("alias", "code"), _load("common")["currency_aliases"].items())
def test_every_currency_alias_is_applied(alias: str, code: str) -> None:
    text = f"ticker,no_of_shares,average_price,currency\nVOD,1,10,{alias}\n"

    (row,) = parse_average_price_csv(io.BytesIO(text.encode())).rows

    assert row.currency == code
