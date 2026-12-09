import io

from equicast.integrations import TradeRow, parse_trades_csv


def test_dated_trades_are_read() -> None:
    result = parse_trades_csv(
        io.BytesIO(
            b"date,ticker,type,no_of_shares,price_native,isin\n2024-01-02,AAPL,buy,1,5,US1\n"
        )
    )

    assert [(r.side, r.isin) for r in result.rows if isinstance(r, TradeRow)] == [("BUY", "US1")]
