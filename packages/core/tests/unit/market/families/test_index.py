import pytest

from equicast.market._families import index
from equicast.market._families.index import index_provider_website

from .index_helpers import _clean_state, _info  # noqa: F401


def test_bundled_file_exists() -> None:
    assert index._BUNDLED_FILE.is_file()
    assert index._BUNDLED_FILE.name == "index.toml"


@pytest.mark.parametrize(
    ("name", "website"),
    [
        ("S&P 500", "https://www.spglobal.com"),
        ("Dow Jones Industrial Average", "https://www.spglobal.com"),
        ("NASDAQ Composite", "https://www.nasdaq.com"),
        ("FTSE 100", "https://www.lseg.com"),
        ("MSCI World", "https://www.msci.com"),
        ("DAX PERFORMANCE-INDEX", "https://www.deutsche-boerse.com"),
        ("Nikkei 225", "https://indexes.nikkei.co.jp"),
        ("HANG SENG INDEX", "https://www.hsi.com.hk"),
    ],
)
def test_shipped_provider_is_found_by_long_name(name: str, website: str) -> None:
    assert index_provider_website(_info(long_name=name)) == website


def test_short_name_is_used_when_long_name_is_missing() -> None:
    assert index_provider_website(_info(short_name="NIFTY 50")) == "https://www.niftyindices.com"


def test_short_name_is_a_fallback_when_long_name_has_no_match() -> None:
    info = _info(long_name="Mystery Index", short_name="S&P 500")
    assert index_provider_website(info) == "https://www.spglobal.com"


def test_long_name_wins_over_short_name() -> None:
    info = _info(long_name="FTSE 100", short_name="MSCI World")
    assert index_provider_website(info) == "https://www.lseg.com"


def test_match_ignores_case() -> None:
    assert index_provider_website(_info(long_name="nasdaq 100")) == "https://www.nasdaq.com"
    assert index_provider_website(_info(long_name="NASDAQ 100")) == "https://www.nasdaq.com"


@pytest.mark.parametrize("quote_type", ["index", "Index", "INDEX"])
def test_quote_type_is_case_insensitive(quote_type: str) -> None:
    info = {"quoteType": quote_type, "longName": "FTSE 100"}
    assert index_provider_website(info) == "https://www.lseg.com"


@pytest.mark.parametrize("quote_type", ["EQUITY", "ETF", "MUTUALFUND", "", None])
def test_other_quote_types_give_empty_string(quote_type: str | None) -> None:
    info = {"quoteType": quote_type, "longName": "FTSE 100"}
    assert index_provider_website(info) == ""


def test_missing_quote_type_gives_empty_string() -> None:
    assert index_provider_website({"longName": "FTSE 100"}) == ""


def test_empty_info_gives_empty_string() -> None:
    assert index_provider_website({}) == ""


def test_index_without_names_gives_empty_string() -> None:
    assert index_provider_website({"quoteType": "INDEX"}) == ""
    assert index_provider_website(_info(None, None)) == ""


def test_unknown_provider_gives_empty_string() -> None:
    assert index_provider_website(_info(long_name="Unknown Provider 42")) == ""


def test_non_string_names_are_tolerated() -> None:
    info = {"quoteType": "INDEX", "longName": 123, "shortName": "FTSE 100"}
    assert index_provider_website(info) == "https://www.lseg.com"


def test_keyword_must_start_at_a_word_boundary() -> None:
    assert index_provider_website(_info(long_name="Abcdax Index")) == ""
    assert index_provider_website(_info(long_name="DAX 40")) == "https://www.deutsche-boerse.com"


def test_keyword_with_symbols_is_matched_literally() -> None:
    assert index_provider_website(_info(long_name="S&P/ASX 200")) == "https://www.spglobal.com"
    assert index_provider_website(_info(long_name="SxP 500")) == ""
