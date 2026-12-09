"""More index tests: extras."""

import threading
from pathlib import Path

import pytest

from equicast.market._families import index
from equicast.market._families.index import index_provider_website, set_extra

from .index_helpers import _clean_state, _info  # noqa: F401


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
    monkeypatch.setattr(index, "_BUNDLED_FILE", custom)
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
