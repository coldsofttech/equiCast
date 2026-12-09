from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from equicast_screener._listings import _catalog as catalog

from equicast import CommunityTickers, ValidationError
from equicast.community._tickers import ticker_request_url

VWRL = {
    "symbol": "vwrl.l",
    "name": "Vanguard FTSE All-World UCITS ETF",
    "type": "etf",
    "exchange": "LSE",
    "region": "GB",
    "currency": "gbp",
}


@pytest.fixture(autouse=True)
def _no_extra_listings() -> Iterator[None]:
    catalog.set_extra_listings([])
    yield
    catalog.set_extra_listings([])


def _community(tmp_path: Path, listings: object, *, stored: bool = False) -> CommunityTickers:
    seed = tmp_path / "seed.json"
    cache = tmp_path / "cache.json"
    (cache if stored else seed).write_text(
        json.dumps({"version": 1, "listings": listings}), encoding="utf-8"
    )
    return CommunityTickers(cache, seed_path=seed)


def test_a_valid_entry_is_normalized(tmp_path: Path) -> None:
    items = _community(tmp_path, [VWRL]).items()

    assert items == [
        {
            "symbol": "VWRL.L",
            "name": "Vanguard FTSE All-World UCITS ETF",
            "type": "ETF",
            "exchange": "LSE",
            "region": "gb",
            "currency": "GBP",
        }
    ]


@pytest.mark.parametrize(
    "entry",
    [
        {"name": "No symbol", "type": "ETF"},
        {"symbol": "X", "type": "ETF"},
        {"symbol": "X", "name": "Unknown type", "type": "BOND"},
        {"symbol": "X", "name": "No type"},
        "VWRL.L",
        None,
    ],
)
def test_a_malformed_entry_is_dropped(tmp_path: Path, entry: object) -> None:
    assert _community(tmp_path, [VWRL, entry]).items() == _community(tmp_path, [VWRL]).items()


def test_a_list_that_is_not_a_list_is_empty(tmp_path: Path) -> None:
    assert _community(tmp_path, {"symbol": "X"}).items() == []


def test_the_stored_list_wins_over_the_shipped_one(tmp_path: Path) -> None:
    seed = tmp_path / "seed.json"
    cache = tmp_path / "cache.json"
    seed.write_text(json.dumps({"listings": [VWRL]}), encoding="utf-8")
    cache.write_text(
        json.dumps({"listings": [{"symbol": "SAP.DE", "name": "SAP SE", "type": "EQUITY"}]}),
        encoding="utf-8",
    )

    stored = CommunityTickers(cache, seed_path=seed).items()
    assert [item["symbol"] for item in stored] == ["SAP.DE"]


def test_apply_adds_the_tickers_to_the_shipped_list(tmp_path: Path) -> None:
    new = {**VWRL, "symbol": "zzzz.l"}
    assert not any(item.symbol == "ZZZZ.L" for item in catalog._all_listings())

    _community(tmp_path, [new]).apply()

    added = next(item for item in catalog._all_listings() if item.symbol == "ZZZZ.L")
    assert (added.instrument_type, added.region, added.currency) == ("ETF", "gb", "GBP")


def test_a_community_entry_replaces_the_shipped_one_with_the_same_symbol(tmp_path: Path) -> None:
    shipped = next(item for item in catalog._all_listings() if item.symbol == "AAPL")
    fixed = {"symbol": "AAPL", "name": "Apple (corrected)", "type": "EQUITY", "region": "us"}

    _community(tmp_path, [fixed]).apply()

    names = [item.name for item in catalog._all_listings() if item.symbol == "AAPL"]
    assert names == ["Apple (corrected)"]
    assert shipped.name != "Apple (corrected)"


def test_a_failed_fetch_keeps_the_stored_list(tmp_path: Path) -> None:
    community = _community(tmp_path, [VWRL], stored=True)
    community._url = "https://invalid.invalid/tickers.json"

    assert community.refresh_and_apply() is False
    assert [item["symbol"] for item in community.items()] == ["VWRL.L"]


def test_the_request_url_is_a_prefilled_issue_with_the_search(tmp_path: Path) -> None:
    from urllib.parse import parse_qs, urlsplit

    url = urlsplit(ticker_request_url(" vwrl.l ", "ETF"))
    query = parse_qs(url.query)

    assert url.path.endswith("/issues/new")
    assert query["title"] == ["[Ticker] VWRL.L: missing ticker"]
    assert query["labels"] == ["ticker-missing"]
    assert "| Symbol searched | VWRL.L |" in query["body"][0]
    assert "| Type | ETF |" in query["body"][0]


@pytest.mark.parametrize("text", ["", "   ", "x" * 51])
def test_a_request_needs_a_symbol_of_sensible_length(text: str) -> None:
    with pytest.raises(ValidationError):
        ticker_request_url(text)
