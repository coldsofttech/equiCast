from __future__ import annotations

import json
from pathlib import Path

import pytest

from equicast._config import _catalog as catalog
from equicast.community import _isin as module
from equicast.community._isin import (
    CommunityIsinList,
    _community_cache_path,
    _isin_pattern,
    _key,
    _overrides_of,
)

from .conftest import Server, write_json

_SETTINGS = catalog._section("isin", catalog._ISIN)
CACHE_FILE = _SETTINGS["cache_file"]
COMMUNITY_URL = _SETTINGS["community_url"]
CONFIG_DIR = _SETTINGS["config_dir"]
FETCH_TIMEOUT = _SETTINGS["fetch_timeout"]
MAX_LIST_BYTES = _SETTINGS["max_list_bytes"]
SEED_FILE = Path(module.__file__).parent / "data" / "isin_overrides.json"
ISIN_PATTERN = _isin_pattern()

VWRL = "IE00B3RBWM25"
APPLE = "US0378331005"


def make(tmp_path: Path, **overrides: str) -> CommunityIsinList:
    write_json(tmp_path / "seed.json", {"overrides": overrides})
    return CommunityIsinList(tmp_path / "cache.json", seed_path=tmp_path / "seed.json")


# --- configuration ------------------------------------------------------------------------------


def test_the_settings_come_from_the_configuration() -> None:
    assert COMMUNITY_URL == "https://coldsofttech.github.io/equiCast/isin-overrides.json"
    assert (CONFIG_DIR, CACHE_FILE) == ("Config", "isin_overrides.json")
    assert (MAX_LIST_BYTES, FETCH_TIMEOUT) == (2_000_000, 10)


def test_the_shipped_seed_is_a_valid_empty_list() -> None:
    assert SEED_FILE.is_file()
    assert CommunityIsinList(Path("nope.json")).items() == {}
    assert json.loads(SEED_FILE.read_text("utf-8"))["overrides"] == {}


def test_the_key_of_the_list() -> None:
    assert CommunityIsinList.KEY == "overrides"


def test_the_cache_path(app_data: Path) -> None:
    assert _community_cache_path() == (
        app_data / "ColdSoft Technologies" / "equiCast" / "Config" / "isin_overrides.json"
    )


def test_the_default_cache_path_is_used_without_one(app_data: Path) -> None:
    community = CommunityIsinList(seed_path=Path("none.json"))
    assert community._path == _community_cache_path()
    assert community._url == COMMUNITY_URL


# --- the isin pattern ---------------------------------------------------------------------------


@pytest.mark.parametrize("isin", [VWRL, APPLE, "GB0002634946", "DE000BAY0017"])
def test_the_pattern_accepts_an_isin(isin: str) -> None:
    assert ISIN_PATTERN.fullmatch(isin)


@pytest.mark.parametrize(
    "isin", ["", "ie00b3rbwm25", "IE00B3RBWM2", "IE00B3RBWM255", "1E00B3RBWM25", "IE00B3RBWM2A"]
)
def test_the_pattern_refuses_other_text(isin: str) -> None:
    assert ISIN_PATTERN.fullmatch(isin) is None


# --- _key and _overrides_of ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("ticker", "exchange", "key"),
    [("vwrl", "lse", "VWRL|LSE"), ("VWRL", "", "VWRL|"), ("Vwrl", "Lse", "VWRL|LSE")],
)
def test_the_key_joins_the_upper_case_pair(ticker: str, exchange: str, key: str) -> None:
    assert _key(ticker, exchange) == key


def test_overrides_are_normalized() -> None:
    assert _overrides_of({"vwrl|lse": VWRL.lower(), "AAPL|": APPLE}) == {
        "VWRL|LSE": VWRL,
        "AAPL|": APPLE,
    }


def test_overrides_without_a_valid_isin_or_key_are_dropped() -> None:
    raw = {"A|": "not an isin", "B|": 5, "C|": None, 7: VWRL, "D|": VWRL + "X", "E|": VWRL}
    assert _overrides_of(raw) == {"E|": VWRL}


@pytest.mark.parametrize("raw", [None, [], "text", 5, [("A|", VWRL)]])
def test_anything_but_an_object_gives_nothing(raw: object) -> None:
    assert _overrides_of(raw) == {}


def test_parse_uses_the_same_rules(tmp_path: Path) -> None:
    assert make(tmp_path).parse({"x|": APPLE}) == {"X|": APPLE}


# --- lookup -------------------------------------------------------------------------------------


def test_lookup_finds_an_exact_match(tmp_path: Path) -> None:
    assert make(tmp_path, **{"VWRL|LSE": VWRL}).lookup("VWRL", "LSE") == VWRL


def test_lookup_ignores_case(tmp_path: Path) -> None:
    assert make(tmp_path, **{"VWRL|LSE": VWRL}).lookup("vwrl", "lse") == VWRL


def test_lookup_falls_back_to_the_ticker_without_an_exchange(tmp_path: Path) -> None:
    assert make(tmp_path, **{"VWRL|": VWRL}).lookup("VWRL", "LSE") == VWRL
    assert make(tmp_path, **{"VWRL|": VWRL}).lookup("VWRL") == VWRL


def test_an_exchange_specific_entry_wins_over_the_general_one(tmp_path: Path) -> None:
    community = make(tmp_path, **{"VWRL|": APPLE, "VWRL|LSE": VWRL})
    assert community.lookup("VWRL", "LSE") == VWRL
    assert community.lookup("VWRL", "AMS") == APPLE


def test_lookup_of_another_exchange_without_a_general_entry(tmp_path: Path) -> None:
    assert make(tmp_path, **{"VWRL|LSE": VWRL}).lookup("VWRL", "AMS") is None
    assert make(tmp_path, **{"VWRL|LSE": VWRL}).lookup("VWRL") is None


def test_lookup_of_an_unknown_ticker(tmp_path: Path) -> None:
    assert make(tmp_path).lookup("NOPE") is None


# --- refresh ------------------------------------------------------------------------------------


def test_refresh_stores_the_valid_overrides(tmp_path: Path, server: Server) -> None:
    server.serve({"version": 2, "overrides": {"vwrl|lse": VWRL, "bad|": "x"}})
    community = make(tmp_path)
    assert community.refresh() is True
    assert community.lookup("VWRL", "LSE") == VWRL
    stored = json.loads((tmp_path / "cache.json").read_text("utf-8"))
    assert stored["overrides"] == {"VWRL|LSE": VWRL}
    assert stored["version"] == 2


def test_a_failed_refresh_keeps_the_stored_list(tmp_path: Path, server: Server) -> None:
    server.error = OSError("offline")
    write_json(tmp_path / "cache.json", {"overrides": {"VWRL|LSE": VWRL}})
    community = CommunityIsinList(tmp_path / "cache.json", seed_path=tmp_path / "none.json")
    assert community.refresh() is False
    assert community.lookup("VWRL", "LSE") == VWRL


def test_the_list_is_fetched_from_its_address(tmp_path: Path, server: Server) -> None:
    server.serve({"overrides": {}})
    make(tmp_path).refresh()
    assert server.requests[0][0].full_url == COMMUNITY_URL


def test_the_module_exposes_its_helpers() -> None:
    assert module.CommunityIsinList is CommunityIsinList
