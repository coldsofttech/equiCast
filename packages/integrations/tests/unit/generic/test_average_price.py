import io

import pytest

from equicast_integrations import ImportParseError, parse_average_price_csv


def test_positions_are_read_and_gbx_is_read_as_pence() -> None:
    result = parse_average_price_csv(
        io.BytesIO(b"ticker,no_of_shares,average_price,currency\naapl,2,10,GBX\n")
    )

    assert [(r.ticker, r.currency) for r in result.rows] == [("aapl", "GBp")]


def test_a_file_missing_a_column_is_refused() -> None:
    with pytest.raises(ImportParseError, match="no_of_shares"):
        parse_average_price_csv(io.BytesIO(b"ticker,average_price\n"))
