import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from equicast_market.families import index
from equicast_market.families.index import index_provider_website, set_extra


@pytest.fixture(autouse=True)
def _clean_state() -> Iterator[None]:
    """Start and end every test with no extras and no cached merge."""
    set_extra([])
    yield
    set_extra([])


def _info(long_name: str | None = None, short_name: str | None = None) -> dict[str, Any]:
    return {"quoteType": "INDEX", "longName": long_name, "shortName": short_name}


def test_bundled_file_exists() -> None:
    assert index.BUNDLED_FILE.is_file()
    assert index.BUNDLED_FILE.name == "index.toml"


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


def test_extra_entry_is_found() -> None:
    set_extra([("acme index", "https://acme.example")])
    assert index_provider_website(_info(long_name="Acme Index 10")) == "https://acme.example"


def test_extra_keyword_is_lowercased() -> None:
    set_extra([("ACME", "https://acme.example")])
    assert index_provider_website(_info(long_name="acme 10")) == "https://acme.example"


def test_extra_is_tried_before_shipped() -> None:
    set_extra([("ftse", "https://override.example")])
    assert index_provider_website(_info(long_name="FTSE 100")) == "https://override.example"


def test_shipped_still_work_with_extras() -> None:
    set_extra([("acme", "https://acme.example")])
    assert index_provider_website(_info(long_name="FTSE 100")) == "https://www.lseg.com"


def test_extras_do_not_apply_to_non_indexes() -> None:
    set_extra([("acme", "https://acme.example")])
    info = {"quoteType": "EQUITY", "longName": "Acme"}
    assert index_provider_website(info) == ""


def test_set_extra_replaces_earlier_extras() -> None:
    set_extra([("acme", "https://acme.example")])
    assert index_provider_website(_info(long_name="Acme")) == "https://acme.example"
    set_extra([("zeta", "https://zeta.example")])
    assert index_provider_website(_info(long_name="Acme")) == ""
    assert index_provider_website(_info(long_name="Zeta")) == "https://zeta.example"


def test_set_extra_applies_after_a_lookup_cached_the_list() -> None:
    assert index_provider_website(_info(long_name="Acme")) == ""
    set_extra([("acme", "https://acme.example")])
    assert index_provider_website(_info(long_name="Acme")) == "https://acme.example"


def test_set_extra_accepts_any_iterable() -> None:
    set_extra(entry for entry in [("acme", "https://acme.example")])
    assert index_provider_website(_info(long_name="Acme")) == "https://acme.example"


def test_extra_keyword_is_escaped() -> None:
    set_extra([("a+b", "https://ab.example")])
    assert index_provider_website(_info(long_name="A+B 10")) == "https://ab.example"
    assert index_provider_website(_info(long_name="aab 10")) == ""


def test_bundled_file_is_read_once() -> None:
    index_provider_website(_info(long_name="FTSE 100"))
    cached = index._merged
    assert cached is not None
    index_provider_website(_info(long_name="MSCI World"))
    assert index._merged is cached


def test_set_extra_resets_the_cache() -> None:
    index_provider_website(_info(long_name="FTSE 100"))
    assert index._merged is not None
    set_extra([("acme", "https://acme.example")])
    assert index._merged is None


def test_non_index_lookup_does_not_read_the_bundled_file() -> None:
    index_provider_website({"quoteType": "EQUITY", "longName": "FTSE 100"})
    assert index._merged is None


def test_uses_a_replaced_bundled_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    custom = tmp_path / "index.toml"
    custom.write_text(
        'providers = [{ keyword = "solo", website = "https://solo.example" }]\n', encoding="utf-8"
    )
    monkeypatch.setattr(index, "BUNDLED_FILE", custom)
    set_extra([])  # drop the cache so the new file is read
    assert index_provider_website(_info(long_name="Solo 10")) == "https://solo.example"
    assert index_provider_website(_info(long_name="FTSE 100")) == ""


def test_bundled_entries_are_well_formed() -> None:
    providers = index._providers()
    assert providers
    for keyword, website in providers:
        assert keyword
        assert website.startswith("https://")


def test_lookups_are_safe_across_threads() -> None:
    results: list[str] = []

    def lookup() -> None:
        results.append(index_provider_website(_info(long_name="FTSE 100")))

    threads = [threading.Thread(target=lookup) for _ in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results == ["https://www.lseg.com"] * 16
