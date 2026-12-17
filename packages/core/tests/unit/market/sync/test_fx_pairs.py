from equicast.market._sync._fx import _pairs


def test_pairs_go_both_ways_and_include_us_dollars() -> None:
    assert _pairs({"GBP"}, {"EUR"}) == [
        "EURGBP=X",
        "GBPEUR=X",
        "GBPUSD=X",
        "USDGBP=X",
    ]


def test_a_currency_is_never_paired_with_itself() -> None:
    assert _pairs({"USD"}, {"USD"}) == []
