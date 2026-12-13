from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from equicast._config import _catalog as catalog
from equicast.community.families import _index as module
from equicast.community.families._index import (
    CommunityIndexProviders,
    _community_cache_path,
)
from equicast.market._families import index as market_fund

from ..conftest import Server, write_json

_SETTINGS = catalog._section("index_providers", catalog._INDEX_PROVIDERS)
CACHE_FILE = _SETTINGS["cache_file"]
COMMUNITY_URL = _SETTINGS["community_url"]
CONFIG_DIR = _SETTINGS["config_dir"]
FETCH_TIMEOUT = _SETTINGS["fetch_timeout"]
MAX_LIST_BYTES = _SETTINGS["max_list_bytes"]
SEED_FILE = Path(module.__file__).parent / "data" / "index.json"

KEY = "providers"
FILE = "index_providers.json"
URL = "https://coldsofttech.github.io/equiCast/index-providers.json"
CLASS = CommunityIndexProviders
SHIPPED = market_fund


def LOOKUP(name: str) -> str:
    return market_fund.index_provider_website({"quoteType": "INDEX", "longName": name})


ENTRY = {"keyword": "Acme Index", "website": "https://acme.example"}


@pytest.fixture(autouse=True)
def _clean_extra() -> Iterator[None]:
    SHIPPED.set_extra([])
    yield
    SHIPPED.set_extra([])


def make(tmp_path: Path, *entries: Any) -> Any:
    write_json(tmp_path / "seed.json", {KEY: list(entries)})
    return CLASS(tmp_path / "cache.json", seed_path=tmp_path / "seed.json")


# --- configuration ------------------------------------------------------------------------------


def test_the_settings_come_from_the_configuration() -> None:
    assert COMMUNITY_URL == URL
    assert (CONFIG_DIR, CACHE_FILE) == ("Config", FILE)
    assert (MAX_LIST_BYTES, FETCH_TIMEOUT) == (200_000, 10)


def test_the_shipped_seed_is_a_valid_empty_list() -> None:
    assert SEED_FILE.is_file()
    assert json.loads(SEED_FILE.read_text("utf-8"))[KEY] == []
    assert CLASS(Path("nope.json")).items() == []


def test_the_key_of_the_list() -> None:
    assert CLASS.KEY == KEY


def test_the_cache_path(app_data: Path) -> None:
    assert _community_cache_path() == (
        app_data / "ColdSoft Technologies" / "equiCast" / "Config" / FILE
    )


def test_the_defaults_are_used_without_arguments(app_data: Path) -> None:
    community = CLASS(seed_path=Path("none.json"))
    assert community._path == _community_cache_path()
    assert community._url == URL


# --- parse --------------------------------------------------------------------------------------


def test_an_entry_is_normalized(tmp_path: Path) -> None:
    assert make(tmp_path).parse(
        [{"keyword": "  ACME Index ", "website": " https://acme.example "}]
    ) == [{"keyword": "acme index", "website": "https://acme.example"}]


@pytest.mark.parametrize(
    "entry",
    [
        {"keyword": "", "website": "https://a.example"},
        {"keyword": "   ", "website": "https://a.example"},
        {"keyword": "acme", "website": ""},
        {"keyword": "acme", "website": "http://a.example"},
        {"keyword": "acme", "website": "ftp://a.example"},
        {"keyword": "acme", "website": "a.example"},
        {"keyword": "acme", "website": "   "},
        {"keyword": "acme"},
        {"website": "https://a.example"},
        {"keyword": 5, "website": "https://a.example"},
        {"keyword": "acme", "website": 5},
        {"keyword": None, "website": None},
        "acme",
        None,
        ["acme", "https://a.example"],
    ],
)
def test_an_unusable_entry_is_dropped(tmp_path: Path, entry: object) -> None:
    assert make(tmp_path).parse([entry]) == []


@pytest.mark.parametrize("raw", [None, {}, {"keyword": "a"}, "text", 5])
def test_anything_but_a_list_gives_nothing(tmp_path: Path, raw: object) -> None:
    assert make(tmp_path).parse(raw) == []


def test_good_entries_survive_bad_ones(tmp_path: Path) -> None:
    result = make(tmp_path).parse(
        [
            ENTRY,
            "junk",
            {"keyword": "x", "website": "http://x"},
            {"keyword": "B", "website": "https://b.example"},
        ]
    )
    assert [item["keyword"] for item in result] == ["acme index", "b"]


def test_order_is_kept(tmp_path: Path) -> None:
    raw = [{"keyword": c, "website": f"https://{c}.example"} for c in "zam"]
    assert [item["keyword"] for item in make(tmp_path).parse(raw)] == ["z", "a", "m"]


def test_items_read_the_seed(tmp_path: Path) -> None:
    assert make(tmp_path, ENTRY).items() == [
        {"keyword": "acme index", "website": "https://acme.example"}
    ]


# --- apply --------------------------------------------------------------------------------------


def test_apply_gives_the_entries_to_the_market_package(tmp_path: Path) -> None:
    assert LOOKUP("Acme Index Ltd") == ""
    make(tmp_path, ENTRY).apply()
    assert LOOKUP("Acme Index Ltd") == "https://acme.example"


def test_applied_entries_are_tried_before_the_shipped_ones(tmp_path: Path) -> None:
    make(tmp_path, {"keyword": "ftse", "website": "https://override.example"}).apply()
    assert LOOKUP("FTSE 100") == "https://override.example"


def test_the_shipped_entries_still_work_after_applying(tmp_path: Path) -> None:
    make(tmp_path, ENTRY).apply()
    assert LOOKUP("FTSE 100") == "https://www.lseg.com"


def test_applying_an_empty_list_clears_the_extras(tmp_path: Path) -> None:
    make(tmp_path, ENTRY).apply()
    CLASS(tmp_path / "none-cache.json", seed_path=tmp_path / "none.json").apply()
    assert LOOKUP("Acme Index Ltd") == ""


# --- refresh_and_apply --------------------------------------------------------------------------


def test_refresh_and_apply_applies_a_new_list(tmp_path: Path, server: Server) -> None:
    server.serve({KEY: [ENTRY]})
    assert make(tmp_path).refresh_and_apply() is True
    assert LOOKUP("Acme Index Ltd") == "https://acme.example"
    assert server.requests[0][0].full_url == URL


def test_refresh_and_apply_applies_nothing_on_failure(tmp_path: Path, server: Server) -> None:
    server.error = OSError("offline")
    assert make(tmp_path, ENTRY).refresh_and_apply() is False
    assert LOOKUP("Acme Index Ltd") == ""


def test_refresh_and_apply_drops_insecure_entries(tmp_path: Path, server: Server) -> None:
    server.serve({KEY: [{"keyword": "evil", "website": "http://evil.example"}, ENTRY]})
    make(tmp_path).refresh_and_apply()
    assert LOOKUP("Evil Capital") == ""
    assert LOOKUP("Acme Index Ltd") == "https://acme.example"


def test_the_module_exposes_its_class() -> None:
    assert module.CommunityIndexProviders is CLASS
