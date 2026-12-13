"""Every reader treats awkward files the same way."""

import io

import pytest

from equicast.integrations import PROVIDERS, ImportParseError, ParseResult

# Each reader's smallest header and one good row.
SAMPLES = {
    "average_price": ("ticker,no_of_shares,average_price", "AAPL,1,10"),
    "trades": ("date,ticker,type,no_of_shares,price_native", "2024-01-02,AAPL,BUY,1,10"),
    "trading212": (
        "Action,Time,Ticker,No. of shares,Price / share,Currency (Price / share),Exchange rate,ID",
        "Market buy,2024-01-02,AAPL,1,10,USD,1,A1",
    ),
}


def _parse(name: str, content: bytes) -> ParseResult:
    return PROVIDERS[name].parse(io.BytesIO(content))


def test_every_provider_has_a_sample() -> None:
    assert set(SAMPLES) == set(PROVIDERS)


@pytest.mark.parametrize("name", SAMPLES)
def test_a_header_only_file_has_no_rows(name: str) -> None:
    result = _parse(name, SAMPLES[name][0].encode())

    assert (list(result.rows), result.invalid_rows) == ([], [])


@pytest.mark.parametrize("name", SAMPLES)
def test_a_bom_crlf_and_blank_rows_are_accepted(name: str) -> None:
    header, row = SAMPLES[name]
    blank = "," * header.count(",")

    result = _parse(name, f"{header}\r\n{blank}\r\n\r\n{row}\r\n".encode("utf-8-sig"))

    assert [r.ticker for r in result.rows] == ["AAPL"]
    assert result.invalid_rows == []


@pytest.mark.parametrize("name", SAMPLES)
@pytest.mark.parametrize(
    ("content", "message"),
    [(b"", "missing required column"), (b"\xff\xfe\x00", "UTF-8")],
)
def test_an_unreadable_file_is_refused(name: str, content: bytes, message: str) -> None:
    with pytest.raises(ImportParseError, match=message):
        _parse(name, content)
