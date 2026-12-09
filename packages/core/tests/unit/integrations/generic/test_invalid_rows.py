import io

import pytest

from equicast.integrations import TradeRow, parse_average_price_csv, parse_trades_csv

_TRADES_HEADER = "date,ticker,type,no_of_shares,price_native,fx_rate,sdrt,fx_fee,external_id\n"


@pytest.mark.parametrize(
    ("line", "reason"),
    [
        (",1,10", "ticker is missing"),
        ("AAPL,,10", "no_of_shares is missing"),
        ("AAPL,two,10", "no_of_shares 'two' is not a number"),
        ("AAPL,1,0", "average_price must be above 0, got '0'"),
        ("AAPL,inf,10", "no_of_shares must be above 0, got 'inf'"),
    ],
)
def test_a_bad_position_is_reported_with_its_reason(line: str, reason: str) -> None:
    result = parse_average_price_csv(io.StringIO(f"ticker,no_of_shares,average_price\n{line}\n"))

    assert not result.rows
    assert [(r.row_number, r.reason) for r in result.invalid_rows] == [(2, reason)]


@pytest.mark.parametrize(
    ("line", "reason"),
    [
        ("2024-01-02,,BUY,1,5,,,,", "ticker is missing"),
        ("02/01/2024,AAPL,BUY,1,5,,,,", "date '02/01/2024' is not YYYY-MM-DD"),
        (",AAPL,BUY,1,5,,,,", "date None is not YYYY-MM-DD"),
        ("2024-01-02,AAPL,HOLD,1,5,,,,", "type must be BUY or SELL, got 'HOLD'"),
        ("2024-01-02,AAPL,BUY,1,5,0,,,", "fx_rate must be above 0"),
        ("2024-01-02,AAPL,BUY,1,5,x,,,", "fx_rate 'x' is not a number"),
        ("2024-01-02,AAPL,BUY,1,5,,-1,,", "sdrt must be 0 or more, got '-1'"),
        ("2024-01-02,AAPL,BUY,1,5,,,nan,", "fx_fee must be 0 or more, got 'nan'"),
    ],
)
def test_a_bad_trade_is_reported_with_its_reason(line: str, reason: str) -> None:
    result = parse_trades_csv(io.StringIO(f"{_TRADES_HEADER}{line}\n"))

    assert not result.rows
    assert [(r.row_number, r.reason) for r in result.invalid_rows] == [(2, reason)]


def test_blank_lines_are_ignored_and_keep_row_numbers() -> None:
    positions = parse_average_price_csv(
        io.StringIO("ticker,no_of_shares,average_price\n,,\nAAPL,1,10\n")
    )
    trades = parse_trades_csv(
        io.StringIO(f"{_TRADES_HEADER},,,,,,,,\n2024-01-02,AAPL,SELL,1,5,1.2,0,0.5,T1\n")
    )

    assert [r.row_number for r in positions.rows] == [3]
    assert [
        (r.row_number, r.fx_rate, r.sdrt, r.fx_fee, r.dedup_key)
        for r in trades.rows
        if isinstance(r, TradeRow)
    ] == [(3, 1.2, 0.0, 0.5, "id:T1")]
    assert not positions.invalid_rows
    assert not trades.invalid_rows
