import pytest

from equicast_integrations import PROVIDERS, detect_provider


def test_every_provider_is_registered_by_its_name() -> None:
    assert {n: (p.name, p.kind) for n, p in PROVIDERS.items()} == {
        "average_price": ("average_price", "positions"),
        "trades": ("trades", "trades"),
        "trading212": ("trading212", "trades"),
    }


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (b"ticker,no_of_shares,average_price\n", "average_price"),
        (b"date,ticker,type,no_of_shares,price_native\n", "trades"),
        (b"Action,Time,ISIN,Ticker,ID\n", "trading212"),
        (b"\xef\xbb\xbfAction,Time (UTC),Ticker\n", "trading212"),
        (b"", "average_price"),
        (b"\xff\xfe", "average_price"),
        (b"nothing,useful\n", "average_price"),
    ],
)
def test_the_provider_is_picked_from_the_header(header: bytes, expected: str) -> None:
    assert detect_provider(header) == expected
