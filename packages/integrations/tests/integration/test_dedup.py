import io
from pathlib import Path

import pytest

from equicast_integrations import TradeRow, parse_trades_csv, parse_trading212

FIXTURES = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "imports"

HEADER = (
    "Action,Time,Ticker,No. of shares,Price / share,Currency (Price / share),Exchange rate,ID\n"
)


def _keys(name: str) -> list[str]:
    parse = parse_trades_csv if name.startswith("generic") else parse_trading212
    with (FIXTURES / name).open("rb") as file:
        return [row.dedup_key for row in parse(file).rows if isinstance(row, TradeRow)]


@pytest.mark.parametrize("name", ["generic/generic-trades.csv", "trading212/trading212-2023.csv"])
def test_importing_a_file_again_gives_the_same_distinct_keys(name: str) -> None:
    keys = _keys(name)

    assert keys == _keys(name)
    assert len(set(keys)) == len(keys)


def test_a_trade_in_two_overlapping_exports_has_one_key() -> None:
    first = _keys("trading212/trading212-2023.csv")
    second = _keys("trading212/trading212-2024.csv")

    assert set(first) & set(second) == {"t212:EOF0002"}


def test_a_row_without_an_id_has_the_same_key_in_another_file() -> None:
    trade = "Market buy,2023-01-05 14:30:12,AAPL,1,10,USD,1,\n"
    other = "Market buy,2023-01-06 14:30:12,MSFT,1,10,USD,1,\n"

    (alone,) = parse_trading212(io.BytesIO((HEADER + trade).encode())).rows
    _, later = parse_trading212(io.BytesIO((HEADER + other + trade).encode())).rows

    assert isinstance(alone, TradeRow)
    assert isinstance(later, TradeRow)
    assert alone.dedup_key == later.dedup_key
    assert alone.dedup_key.startswith("hash:")
