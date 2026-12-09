from pathlib import Path

import pytest

from equicast_integrations import PROVIDERS, ParseResult, detect_provider

FIXTURES = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "imports"


def _import(name: str) -> tuple[str, ParseResult]:
    content = (FIXTURES / name).read_bytes()
    provider = detect_provider(content)
    with (FIXTURES / name).open("rb") as file:
        return provider, PROVIDERS[provider].parse(file)


@pytest.mark.parametrize(
    ("name", "provider", "tickers", "invalid"),
    [
        (
            "generic/generic-average-price.csv",
            "average_price",
            ["AAPL", "MSFT", "VOD.L", "VWRL.L", "AAPL", "AMZN"],
            [8, 9, 10],
        ),
        (
            "generic/generic-trades.csv",
            "trades",
            ["AAPL", "AAPL", "AAPL", "VOD.L", "VOD.L", "MSFT", "MSFT", "AMZN", "AMZN"],
            [11, 12],
        ),
        (
            "trading212/trading212-2023.csv",
            "trading212",
            ["AAPL", "VUSA", "AAPL", "NKE"],
            [8],
        ),
        (
            "trading212/trading212-2024.csv",
            "trading212",
            ["VUSA", "VUSA", "AAPL", "PYPL"],
            [],
        ),
        (
            "trading212/trading212-2025.csv",
            "trading212",
            ["MSFT", "VOD", "VWRL", "MSFT", "AAPL", "VOD", "AMZN"],
            [],
        ),
        (
            "trading212/trading212-no-isin-match.csv",
            "trading212",
            ["ZZQA", "QXTB", "NOIS", "ZZQA"],
            [],
        ),
    ],
)
def test_a_file_is_detected_and_read(
    name: str, provider: str, tickers: list[str], invalid: list[int]
) -> None:
    detected, result = _import(name)

    assert detected == provider
    assert [row.ticker for row in result.rows] == tickers
    assert [row.row_number for row in result.invalid_rows] == invalid


def test_what_is_not_a_trade_is_counted_and_corporate_actions_are_listed() -> None:
    _, result = _import("trading212/trading212-2023.csv")

    assert result.skipped == {
        "Deposit": 1,
        "Dividend (Ordinary)": 1,
        "Stock split open": 1,
        "Interest on cash": 1,
    }
    assert [(a.ticker, a.action) for a in result.corporate_actions] == [
        ("TSLA", "Stock split open")
    ]
