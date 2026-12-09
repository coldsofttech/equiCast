"""The community lists: fetched, kept on disk and fed into the other packages."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast import (
    CommunityFundFamilies,
    CommunityIndexProviders,
    CommunityTickers,
    IsinSource,
    IsinStore,
)
from equicast._config import _catalog as catalog
from equicast.community import CommunityIsinList
from equicast.community.families import _fund as fund_module
from equicast.market._families import fund as market_fund
from equicast.market._families import index as market_index
from equicast.screener._listings import _catalog as listings

from .conftest import Server

URLS = {
    "fund": catalog._section("fund_families", catalog._FUND_FAMILIES)["community_url"],
    "index": catalog._section("index_providers", catalog._INDEX_PROVIDERS)["community_url"],
    "tickers": catalog._section("tickers", catalog._TICKERS)["community_url"],
    "isin": catalog._section("isin", catalog._ISIN)["community_url"],
}
VWRL = "IE00B3RBWM25"
APPLE = "US0378331005"


@pytest.fixture(autouse=True)
def _clean_extras() -> Iterator[None]:
    for reset in (market_fund.set_extra, market_index.set_extra, listings.set_extra_listings):
        reset([])
    yield
    for reset in (market_fund.set_extra, market_index.set_extra, listings.set_extra_listings):
        reset([])


def test_a_published_fund_family_reaches_the_market_package(server: Server) -> None:
    server.publish(
        URLS["fund"],
        {"version": 1, "families": [{"keyword": "Acme Funds", "website": "https://acme.example"}]},
        etag='"v1"',
    )
    assert market_fund.fund_family_website("Acme Funds Ltd") == ""
    assert CommunityFundFamilies().refresh_and_apply() is True
    assert market_fund.fund_family_website("Acme Funds Ltd") == "https://acme.example"
    assert market_fund.fund_family_website("Vanguard") == "https://www.vanguard.com"


def test_a_published_index_provider_reaches_the_market_package(server: Server) -> None:
    server.publish(
        URLS["index"],
        {"providers": [{"keyword": "acme", "website": "https://acme.example"}]},
    )
    CommunityIndexProviders().refresh_and_apply()
    info = {"quoteType": "INDEX", "longName": "ACME 100"}
    assert market_index.index_provider_website(info) == "https://acme.example"


def test_published_tickers_reach_the_screeners_listings(server: Server) -> None:
    server.publish(
        URLS["tickers"],
        {
            "listings": [
                {
                    "symbol": "newco",
                    "name": "NewCo plc",
                    "type": "equity",
                    "exchange": "LSE",
                    "region": "GB",
                    "currency": "gbp",
                }
            ]
        },
    )
    assert CommunityTickers().refresh_and_apply() is True
    found = {listing.symbol: listing for listing in listings._all_listings()}
    assert (found["NEWCO"].name, found["NEWCO"].currency, found["NEWCO"].region) == (
        "NewCo plc",
        "GBP",
        "gb",
    )


def test_a_downloaded_list_is_kept_on_disk_and_used_after_a_restart(
    server: Server, tmp_path: Path
) -> None:
    server.publish(
        URLS["fund"],
        {"families": [{"keyword": "acme", "website": "https://acme.example"}]},
        etag='"v1"',
    )
    CommunityFundFamilies().refresh_and_apply()
    stored = json.loads(fund_module._community_cache_path().read_text("utf-8"))
    assert stored["etag"] == '"v1"'
    assert stored["families"] == [{"keyword": "acme", "website": "https://acme.example"}]

    market_fund.set_extra([])
    server.offline = True
    restarted = CommunityFundFamilies()
    restarted.apply()
    assert market_fund.fund_family_website("Acme Funds") == "https://acme.example"


def test_going_offline_keeps_the_last_list(server: Server) -> None:
    server.publish(
        URLS["fund"],
        {"families": [{"keyword": "acme", "website": "https://acme.example"}]},
    )
    community = CommunityFundFamilies()
    community.refresh_and_apply()
    server.offline = True
    assert community.refresh_and_apply() is False
    assert market_fund.fund_family_website("Acme Funds") == "https://acme.example"


def test_the_stored_etag_is_sent_on_the_next_refresh(server: Server) -> None:
    server.publish(URLS["fund"], {"families": []}, etag='"v7"')
    CommunityFundFamilies().refresh()
    CommunityFundFamilies().refresh()
    assert server.requests[0].get_header("If-none-match") is None
    assert server.requests[1].get_header("If-none-match") == '"v7"'


def test_a_newer_list_replaces_the_older_one(server: Server) -> None:
    url = URLS["fund"]
    server.publish(url, {"families": [{"keyword": "old", "website": "https://old.example"}]})
    community = CommunityFundFamilies()
    community.refresh_and_apply()
    server.publish(url, {"families": [{"keyword": "new", "website": "https://new.example"}]})
    community.refresh_and_apply()
    assert market_fund.fund_family_website("Old Capital") == ""
    assert market_fund.fund_family_website("New Capital") == "https://new.example"


def test_unsafe_or_broken_entries_never_reach_the_market_package(server: Server) -> None:
    server.publish(
        URLS["fund"],
        {
            "families": [
                {"keyword": "evil", "website": "http://evil.example"},
                {"keyword": "", "website": "https://empty.example"},
                {"keyword": 7, "website": "https://num.example"},
                "junk",
                {"keyword": "fine", "website": "https://fine.example"},
            ]
        },
    )
    CommunityFundFamilies().refresh_and_apply()
    assert market_fund.fund_family_website("Evil Capital") == ""
    assert market_fund.fund_family_website("Fine Capital") == "https://fine.example"


# --- the ISIN list and the ISIN store ------------------------------------------------------------


def test_a_published_isin_is_resolved_as_a_community_isin(server: Server, db_path: Path) -> None:
    server.publish(URLS["isin"], {"overrides": {"vwrl|lse": VWRL, "bad|": "x"}})
    community = CommunityIsinList()
    assert community.refresh() is True
    store = IsinStore(db_path, community)
    resolved = store.resolve(1, "vwrl", "LSE", provider_isin=APPLE)
    assert (resolved.isin, resolved.source) == (VWRL, IsinSource.COMMUNITY)  # type: ignore[union-attr]
    assert store.resolve(1, "BAD", "") is None


def test_the_isin_sources_are_tried_in_order_through_the_whole_stack(
    server: Server, db_path: Path
) -> None:
    server.publish(URLS["isin"], {"overrides": {"VWRL|": VWRL}})
    store = IsinStore(db_path)
    store.refresh_community()

    assert store.resolve(1, "VWRL", "LSE", APPLE).source is IsinSource.COMMUNITY  # type: ignore[union-attr]
    store.set_override(1, "VWRL", "LSE", APPLE)
    assert store.resolve(1, "VWRL", "LSE").source is IsinSource.USER  # type: ignore[union-attr]
    assert store.resolve(2, "VWRL", "LSE").source is IsinSource.COMMUNITY  # type: ignore[union-attr]
    assert store.resolve(1, "MSFT", "NMS", APPLE).source is IsinSource.PROVIDER  # type: ignore[union-attr]
    assert store.resolve(1, "MSFT", "NMS") is None
    assert store.clear_override(1, "VWRL", "LSE") is True
    assert store.resolve(1, "VWRL", "LSE").source is IsinSource.COMMUNITY  # type: ignore[union-attr]


def test_user_overrides_are_kept_in_the_database_across_restarts(db_path: Path) -> None:
    IsinStore(db_path).set_override(1, "VWRL", "LSE", VWRL.lower())
    again = IsinStore(db_path)
    assert again.resolve(1, "vwrl", "lse").isin == VWRL  # type: ignore[union-attr]


def test_a_missing_isin_can_be_reported_with_a_prefilled_issue(db_path: Path) -> None:
    from urllib.parse import parse_qsl, urlparse

    url = IsinStore(db_path).report_url("VWRL", "Vanguard FTSE", "LSE", "ETF", "yahoo_finance")
    fields = dict(parse_qsl(urlparse(url).query))
    assert fields["title"] == "[ISIN] VWRL.LSE: missing ISIN"
    assert fields["labels"] == "isin-missing"
    assert "| Name | Vanguard FTSE |" in fields["body"]
