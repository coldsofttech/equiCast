"""An import's ISINs are saved with the instruments, where the vendor gave none."""

import pytest

from equicast.imports._ticker_mapping import ImportInstrument
from equicast.market._cache import CachedProvider
from equicast.market._models import InstrumentDetails

from .fakes import DAY, FakeProvider, later

_AMAZON = "US0231351067"


def _found(symbol: str, isin: str | None) -> ImportInstrument:
    return ImportInstrument(
        source_ticker="AMZN",
        isin=isin,
        currency="USD",
        symbol=symbol,
        match="isin",
        name="Amazon.com, Inc.",
        instrument_type="EQUITY",
        exchange="NASDAQ",
    )


def test_a_new_symbol_gets_a_row_that_the_vendor_still_completes(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    cached._info._instruments._remember_isins([_found("AMZN", _AMAZON)])
    vendor.results["details"] = InstrumentDetails(
        "AMZN", "Amazon.com, Inc.", website="https://a.com"
    )
    found = cached.details("AMZN")
    assert vendor.count("details") == 1
    assert found is not None
    assert found.website == "https://a.com"
    stored = cached._info._instruments._get("AMZN")
    assert stored is not None
    assert (stored[0].isin, stored[0].tax_domicile) == (_AMAZON, "US")


def test_the_vendor_blank_isin_does_not_erase_a_saved_one(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    vendor.results["details"] = InstrumentDetails("AMZN", "Amazon.com, Inc.")
    cached.details("AMZN")
    cached._info._instruments._remember_isins([_found("AMZN", _AMAZON)])
    later(monkeypatch, 31 * DAY)
    cached.details("AMZN")
    stored = cached._info._instruments._get("AMZN")
    assert stored is not None
    assert stored[0].isin == _AMAZON


def test_a_stored_isin_is_kept_and_a_bad_one_is_ignored(cached: CachedProvider) -> None:
    store = cached._info._instruments
    store._remember_isins([_found("AMZN", _AMAZON)])
    store._remember_isins(
        [_found("AMZN", "GB00B3W40C23"), _found("TSLA", "nope"), _found("X", None)]
    )
    kept = store._get("AMZN")
    assert kept is not None
    assert kept[0].isin == _AMAZON
    assert store._get("TSLA") is None
    assert store._get("X") is None
