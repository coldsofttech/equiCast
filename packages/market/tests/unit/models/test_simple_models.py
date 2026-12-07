import dataclasses
from datetime import date, datetime

import pytest

from equicast_market.models import (
    CompanyProfile,
    Dividend,
    Instrument,
    InstrumentDetails,
    NewsArticle,
    Officer,
    PriceBar,
    Quote,
)


def test_officer_holds_name_and_role() -> None:
    officer = Officer("Jane Doe", "CEO")
    assert (officer.name, officer.role) == ("Jane Doe", "CEO")


def test_officer_requires_both_fields() -> None:
    with pytest.raises(TypeError):
        Officer("Jane Doe")  # type: ignore[call-arg]


def test_dividend_holds_date_and_amount() -> None:
    dividend = Dividend(date(2026, 3, 1), 0.25)
    assert dividend.date == date(2026, 3, 1)
    assert dividend.amount == 0.25


def test_price_bar_holds_ohlcv() -> None:
    bar = PriceBar(date(2026, 3, 1), 1.0, 3.0, 0.5, 2.0, 1000.0)
    assert (bar.day, bar.open, bar.high, bar.low, bar.close, bar.volume) == (
        date(2026, 3, 1),
        1.0,
        3.0,
        0.5,
        2.0,
        1000.0,
    )


def test_quote_defaults() -> None:
    quote = Quote(10.0)
    assert quote.price == 10.0
    assert quote.previous_close is None
    assert quote.currency == ""


def test_quote_with_all_fields() -> None:
    quote = Quote(10.0, 9.5, "USD")
    assert (quote.previous_close, quote.currency) == (9.5, "USD")


def test_instrument_defaults() -> None:
    instrument = Instrument("AAPL")
    assert instrument.symbol == "AAPL"
    assert instrument.name == ""
    assert instrument.exchange == ""
    assert instrument.instrument_type == ""
    assert instrument.website == ""


def test_instrument_requires_symbol() -> None:
    with pytest.raises(TypeError):
        Instrument()  # type: ignore[call-arg]


def test_instrument_details_defaults() -> None:
    details = InstrumentDetails("AAPL")
    assert details.symbol == "AAPL"
    for field in ("name", "exchange", "quote_type", "isin", "tax_domicile", "website"):
        assert getattr(details, field) == ""


def test_instrument_details_with_values() -> None:
    details = InstrumentDetails("SAP.DE", "SAP SE", "GER", "EQUITY", "DE0007164600", "DE")
    assert details.isin == "DE0007164600"
    assert details.tax_domicile == "DE"


def test_news_article_defaults() -> None:
    published = datetime(2026, 3, 1, 12)
    article = NewsArticle("Title", "Publisher", "https://x.example/a", published)
    assert article.published == published
    assert article.summary == ""
    assert article.image == ""


def test_news_article_requires_core_fields() -> None:
    with pytest.raises(TypeError):
        NewsArticle("Title")  # type: ignore[call-arg]


def test_company_profile_defaults() -> None:
    profile = CompanyProfile()
    for field in (
        "description",
        "sector",
        "industry",
        "website",
        "address",
        "country",
        "region",
        "first_trade_date",
    ):
        assert getattr(profile, field) == ""
    assert profile.employees is None
    assert profile.ceos == ()


def test_company_profile_holds_officers() -> None:
    ceos = (Officer("Jane Doe", "CEO"), Officer("John Roe", "Co-CEO"))
    profile = CompanyProfile(employees=100, ceos=ceos)
    assert profile.ceos == ceos
    assert profile.employees == 100


@pytest.mark.parametrize(
    "instance",
    [
        Officer("a", "b"),
        Dividend(date(2026, 1, 1), 1.0),
        PriceBar(date(2026, 1, 1), 1, 1, 1, 1, 1),
        Quote(1.0),
        Instrument("A"),
        InstrumentDetails("A"),
        NewsArticle("t", "p", "u", datetime(2026, 1, 1)),
        CompanyProfile(),
    ],
)
def test_instances_are_immutable(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")


def test_equal_instances_compare_equal_and_hash_alike() -> None:
    assert Quote(1.0, 2.0, "USD") == Quote(1.0, 2.0, "USD")
    assert hash(Quote(1.0, 2.0, "USD")) == hash(Quote(1.0, 2.0, "USD"))
    assert Quote(1.0) != Quote(2.0)
    assert Officer("a", "b") != Officer("a", "c")
