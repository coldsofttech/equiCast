import io

import pytest

import equicast.integrations
from equicast.integrations import ImportParseError, parse_average_price_csv, parse_trading212


def test_dir_lists_every_public_name() -> None:
    assert dir(equicast.integrations) == sorted(equicast.integrations.__all__)


def test_an_unknown_name_is_not_an_attribute() -> None:
    with pytest.raises(AttributeError, match="nothing_here"):
        _ = equicast.integrations.nothing_here


def test_an_empty_file_is_missing_every_column() -> None:
    with pytest.raises(ImportParseError, match="ticker, no_of_shares, average_price"):
        parse_average_price_csv(io.BytesIO(b""))


def test_a_file_that_is_not_utf8_is_refused() -> None:
    with pytest.raises(ImportParseError, match="not UTF-8"):
        parse_trading212(io.BytesIO(b"\xff\xfe\x00"))
