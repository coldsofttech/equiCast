import threading
from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast.market._families import fund
from equicast.market._families.fund import fund_family_website, set_extra


@pytest.fixture(autouse=True)
def _clean_state() -> Iterator[None]:
    """Start and end every test with no extras and no cached merge."""
    set_extra([])
    yield
    set_extra([])


def test_bundled_file_exists() -> None:
    assert fund._BUNDLED_FILE.is_file()
    assert fund._BUNDLED_FILE.name == "fund.toml"


@pytest.mark.parametrize(
    ("name", "website"),
    [
        ("Vanguard", "https://www.vanguard.com"),
        ("iShares", "https://www.ishares.com"),
        ("SPDR S&P 500 ETF Trust", "https://www.ssga.com"),
        ("Invesco Capital Management", "https://www.invesco.com"),
    ],
)
def test_shipped_family_is_found(name: str, website: str) -> None:
    assert fund_family_website(name) == website


def test_match_ignores_case() -> None:
    assert fund_family_website("VANGUARD GROUP") == fund_family_website("vanguard group")
    assert fund_family_website("VANGUARD GROUP") == "https://www.vanguard.com"


def test_keyword_may_appear_inside_a_longer_name() -> None:
    assert fund_family_website("The Vanguard Group, Inc.") == "https://www.vanguard.com"


def test_keyword_with_spaces_and_symbols_is_matched_literally() -> None:
    assert fund_family_website("Legal & General Investment") == "https://www.lgim.com"
    assert fund_family_website("L&G Cyber Security") == "https://www.lgim.com"
    assert fund_family_website("J.P. Morgan Asset Management") == "https://am.jpmorgan.com"


def test_keyword_must_start_at_a_word_boundary() -> None:
    # "dws" must not match inside "kdwsx", while a word starting with it does.
    assert fund_family_website("Akdwsx Funds") == ""
    assert fund_family_website("DWS Group") == "https://etf.dws.com"


def test_keyword_may_be_a_word_prefix() -> None:
    assert fund_family_website("iSharesCore S&P") == "https://www.ishares.com"


def test_longer_keyword_listed_first_wins() -> None:
    assert fund_family_website("Charles Schwab Investment Management") == (
        "https://www.schwabassetmanagement.com"
    )


def test_unknown_name_gives_empty_string() -> None:
    assert fund_family_website("Totally Unknown Capital") == ""


def test_no_names_gives_empty_string() -> None:
    assert fund_family_website() == ""


def test_empty_name_gives_empty_string() -> None:
    assert fund_family_website("") == ""


def test_first_matching_name_wins() -> None:
    assert fund_family_website("Vanguard", "iShares") == "https://www.vanguard.com"


def test_later_name_is_a_fallback() -> None:
    assert fund_family_website("Unknown Co", "iShares Core MSCI") == "https://www.ishares.com"


def test_name_order_beats_keyword_order() -> None:
    # "invesco" is listed after "vanguard", but the first name decides.
    assert fund_family_website("Invesco", "Vanguard") == "https://www.invesco.com"


def test_extra_entry_is_found() -> None:
    set_extra([("acme funds", "https://acme.example")])
    assert fund_family_website("Acme Funds Ltd") == "https://acme.example"


def test_extra_keyword_is_lowercased() -> None:
    set_extra([("ACME", "https://acme.example")])
    assert fund_family_website("acme trust") == "https://acme.example"


def test_extra_is_tried_before_shipped() -> None:
    set_extra([("vanguard", "https://override.example")])
    assert fund_family_website("Vanguard") == "https://override.example"


def test_shipped_still_work_with_extras() -> None:
    set_extra([("acme", "https://acme.example")])
    assert fund_family_website("iShares") == "https://www.ishares.com"


def test_first_extra_wins_among_extras() -> None:
    set_extra([("acme", "https://one.example"), ("acme", "https://two.example")])
    assert fund_family_website("Acme") == "https://one.example"


def test_set_extra_replaces_earlier_extras() -> None:
    set_extra([("acme", "https://acme.example")])
    assert fund_family_website("Acme") == "https://acme.example"
    set_extra([("zeta", "https://zeta.example")])
    assert fund_family_website("Acme") == ""
    assert fund_family_website("Zeta") == "https://zeta.example"


def test_set_extra_applies_after_a_lookup_cached_the_list() -> None:
    assert fund_family_website("Acme") == ""
    set_extra([("acme", "https://acme.example")])
    assert fund_family_website("Acme") == "https://acme.example"


def test_set_extra_empty_clears_extras() -> None:
    set_extra([("acme", "https://acme.example")])
    set_extra([])
    assert fund_family_website("Acme") == ""


def test_set_extra_accepts_any_iterable() -> None:
    set_extra(entry for entry in [("acme", "https://acme.example")])
    assert fund_family_website("Acme") == "https://acme.example"


def test_extra_keyword_is_escaped() -> None:
    set_extra([("a+b", "https://ab.example")])
    assert fund_family_website("A+B Funds") == "https://ab.example"
    assert fund_family_website("aab Funds") == ""


def test_bundled_file_is_read_once() -> None:
    fund_family_website("Vanguard")
    cached = fund._merged
    assert cached is not None
    fund_family_website("iShares")
    assert fund._merged is cached


def test_set_extra_resets_the_cache() -> None:
    fund_family_website("Vanguard")
    assert fund._merged is not None
    set_extra([("acme", "https://acme.example")])
    assert fund._merged is None


def test_uses_a_replaced_bundled_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    custom = tmp_path / "fund.toml"
    custom.write_text(
        'families = [{ keyword = "solo", website = "https://solo.example" }]\n', encoding="utf-8"
    )
    monkeypatch.setattr(fund, "_BUNDLED_FILE", custom)
    set_extra([])  # drop the cache so the new file is read
    assert fund_family_website("Solo Capital") == "https://solo.example"
    assert fund_family_website("Vanguard") == ""


def test_bundled_entries_are_well_formed() -> None:
    families = fund._families()
    assert families
    for keyword, website in families:
        assert keyword
        assert website.startswith("https://")


def test_lookups_are_safe_across_threads() -> None:
    set_extra([])
    results: list[str] = []

    def lookup() -> None:
        results.append(fund_family_website("Vanguard"))

    threads = [threading.Thread(target=lookup) for _ in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results == ["https://www.vanguard.com"] * 16
