from equicast_market._models import InstrumentDetails


def test_instrument_details_defaults() -> None:
    details = InstrumentDetails("AAPL")
    assert details.symbol == "AAPL"
    for field in ("name", "exchange", "quote_type", "isin", "tax_domicile", "website"):
        assert getattr(details, field) == ""


def test_instrument_details_with_values() -> None:
    details = InstrumentDetails("SAP.DE", "SAP SE", "GER", "EQUITY", "DE0007164600", "DE")
    assert details.isin == "DE0007164600"
    assert details.tax_domicile == "DE"
