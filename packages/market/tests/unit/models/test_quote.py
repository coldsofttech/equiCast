from equicast_market._models import Quote


def test_quote_defaults() -> None:
    quote = Quote(10.0)
    assert quote.price == 10.0
    assert quote.previous_close is None
    assert quote.currency == ""


def test_quote_with_all_fields() -> None:
    quote = Quote(10.0, 9.5, "USD")
    assert (quote.previous_close, quote.currency) == (9.5, "USD")
