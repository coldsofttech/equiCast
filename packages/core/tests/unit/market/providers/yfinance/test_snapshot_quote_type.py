"""The kind of instrument a batch quote carries."""

from equicast.market.providers.yfinance.snapshots import snapshot_from_quote


def test_a_snapshot_carries_the_vendors_kind_of_instrument() -> None:
    assert snapshot_from_quote({"symbol": "VWRL.L", "quoteType": "ETF"}).quote_type == "ETF"


def test_a_quote_without_a_kind_gives_an_empty_one() -> None:
    assert snapshot_from_quote({"symbol": "X"}).quote_type == ""
