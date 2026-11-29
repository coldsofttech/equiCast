import sqlite3
from pathlib import Path

import pytest
from equicast_market import Snapshot
from equicast_screener import Listing

from equicast_screener import ScreenerStore, ScreenFilter
from equicast_screener.duplicates import Listed, secondary_listings, traded_dollars

RATES = {"USD": 1.0, "MXN": 0.05, "GBp": 1.25, "EUR": 1.1}


def _listed(
    symbol: str,
    exchange: str,
    cap: float,
    *,
    name: str = "Apple Inc.",
    currency: str = "USD",
    price: float = 100.0,
    volume: float | None = 1_000_000,
) -> Listed:
    return Listed(symbol, name, exchange, currency, price, volume, cap)


def test_the_listing_that_trades_the_most_dollars_is_the_main_one() -> None:
    items = [
        _listed("AAPL", "NMS", 5.2e12, volume=50_000_000),
        _listed("AAPL.MX", "MEX", 5.2e12, currency="MXN", price=2000.0, volume=10_000),
        _listed("0R2V.L", "LSE", 5.3e12, volume=2_000_000),
    ]

    assert secondary_listings(items, RATES) == {"AAPL.MX", "0R2V.L"}


def test_a_chain_of_close_market_caps_is_one_company() -> None:
    # Each step is within the tolerance of the one before, though the ends are further apart.
    items = [
        _listed("NVDA.X", "NMS", 3.1e12, name="NVIDIA Corporation", volume=100),
        _listed("NVDA.Y", "BER", 3.5e12, name="NVIDIA Corporation", volume=100),
        _listed("NVDA", "NMS", 3.9e12, name="NVIDIA Corporation", volume=90_000_000),
        _listed("NVDA80.BK", "SET", 3.7e12, name="NVIDIA Corporation", volume=100),
    ]

    # The main listing is on the Nasdaq, so only the copies on other exchanges are hidden.
    assert secondary_listings(items, RATES) == {"NVDA.Y", "NVDA80.BK"}


def test_share_classes_on_one_exchange_are_all_kept() -> None:
    items = [
        _listed("GOOG", "NMS", 3.4e12, name="Alphabet Inc."),
        _listed("GOOGL", "NMS", 3.4e12, name="Alphabet Inc."),
    ]

    assert secondary_listings(items, RATES) == set()


def test_companies_with_one_name_and_very_different_sizes_are_not_the_same() -> None:
    items = [
        _listed("ABC", "NMS", 5e12, name="Delta Corp"),
        _listed("ABC.L", "LSE", 2e8, name="Delta Corp"),
    ]

    assert secondary_listings(items, RATES) == set()


def test_names_match_whatever_the_punctuation_and_case() -> None:
    items = [
        _listed("SAP", "NYQ", 2.2e11, name="SAP SE", volume=3_000_000),
        _listed("SAP.DE", "GER", 2.2e11, name="S.A.P. se", currency="EUR", volume=500_000),
    ]

    assert secondary_listings(items, RATES) == {"SAP.DE"}


def test_a_plain_ticker_wins_a_tie_with_no_volume_known() -> None:
    items = [
        _listed("AAPL.MX", "MEX", 5.2e12, volume=None),
        _listed("AAPL", "NMS", 5.2e12, volume=None),
    ]

    assert secondary_listings(items, RATES) == {"AAPL.MX"}


def test_dollars_traded_allow_for_pence() -> None:
    pence = _listed("SHEL.L", "LSE", 2e11, currency="GBp", price=2700.0, volume=1_000_000)

    assert traded_dollars(pence, RATES) == pytest.approx(27.0 * 1_000_000 * 1.25)
    assert traded_dollars(_listed("X", "NMS", 1.0, volume=None), RATES) == 0.0
    assert traded_dollars(_listed("X", "NMS", 1.0, currency="ZZZ"), RATES) == 0.0


def _store(tmp_path: Path) -> ScreenerStore:
    store = ScreenerStore(tmp_path / "screener.db")
    store.sync_listings(
        [
            Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD"),
            Listing("AAPL.MX", "Apple Inc.", "EQUITY", "MEX", "mx", "MXN"),
            Listing("SHEL.L", "Shell plc", "EQUITY", "LSE", "gb", "GBP"),
        ]
    )
    store.apply(
        ["AAPL", "AAPL.MX", "SHEL.L"],
        [
            Snapshot("AAPL", currency="USD", price=200.0, market_cap=3e12, average_volume=5e7),
            Snapshot("AAPL.MX", currency="MXN", price=4000.0, market_cap=6e13, average_volume=1e3),
            Snapshot("SHEL.L", currency="GBP", price=27.0, market_cap=2e11, average_volume=1e6),
        ],
        RATES | {"GBP": 1.25},
        1.0,
    )
    return store


def test_a_screen_shows_a_company_once_unless_asked_for_every_listing(tmp_path: Path) -> None:
    store = _store(tmp_path)

    assert store.mark_primary(RATES | {"GBP": 1.25}) == 1

    hidden = store.query(ScreenFilter())
    shown = store.query(ScreenFilter(include_duplicates=True))
    assert [row.symbol for row in hidden.rows] == ["AAPL", "SHEL.L"]
    assert {row.symbol for row in shown.rows} == {"AAPL", "AAPL.MX", "SHEL.L"}


def test_a_copy_is_still_found_by_name_search(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.mark_primary(RATES | {"GBP": 1.25})

    assert "AAPL.MX" in [row.symbol for row in store.search("aapl.mx", 5)]


def test_marking_again_recomputes_from_scratch(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.mark_primary(RATES | {"GBP": 1.25})
    store.sync_listings([Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD")])

    assert store.mark_primary(RATES) == 0
    assert [row.symbol for row in store.query(ScreenFilter()).rows] == ["AAPL"]


def test_a_database_from_an_older_version_gains_the_new_columns(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"
    with sqlite3.connect(path) as old:
        old.execute(
            "CREATE TABLE instruments (symbol TEXT PRIMARY KEY, name TEXT NOT NULL,"
            " type TEXT NOT NULL, exchange TEXT NOT NULL DEFAULT '',"
            " region TEXT NOT NULL DEFAULT '', currency TEXT NOT NULL DEFAULT '',"
            " price REAL, change_percent REAL, market_cap REAL, market_cap_usd REAL,"
            " pe_ratio REAL, dividend_yield REAL, updated_at REAL, failed_at REAL)"
        )
        old.execute(
            "INSERT INTO instruments (symbol, name, type, price)"
            " VALUES ('A', 'A Co', 'EQUITY', 1)"
        )

    store = ScreenerStore(path)

    assert [row.symbol for row in store.query(ScreenFilter()).rows] == ["A"]
    assert store.mark_primary({}) == 0


def test_a_market_cap_far_beyond_what_the_stock_trades_is_ignored(tmp_path: Path) -> None:
    store = ScreenerStore(tmp_path / "screener.db")
    store.sync_listings(
        [
            Listing("BDR34.SA", "Some DRN", "EQUITY", "SAO", "br", "BRL"),
            Listing("REAL", "Real Co", "EQUITY", "NMS", "us", "USD"),
        ]
    )
    store.apply(
        ["BDR34.SA", "REAL"],
        [
            # Trades about $300 a day, yet claims a $5.6 trillion market cap.
            Snapshot("BDR34.SA", currency="BRL", price=54.0, market_cap=3.1e13, average_volume=31),
            Snapshot("REAL", currency="USD", price=10.0, market_cap=5e9, average_volume=2e6),
        ],
        {"USD": 1.0, "BRL": 0.18},
        1.0,
    )

    rows = {row.symbol: row for row in store.query(ScreenFilter()).rows}

    assert rows["BDR34.SA"].market_cap_usd is None
    assert rows["REAL"].market_cap_usd == pytest.approx(5e9)


def test_filling_in_missing_conversions_does_not_bring_back_an_impossible_market_cap(
    tmp_path: Path,
) -> None:
    store = ScreenerStore(tmp_path / "screener.db")
    store.sync_listings(
        [
            Listing("BDR34.SA", "Some DRN", "EQUITY", "SAO", "br", "BRL"),
            Listing("NEW", "New Co", "EQUITY", "NMS", "us", "EUR"),
        ]
    )
    # Stored with no rate known, so neither has a dollar market cap yet.
    store.apply(
        ["BDR34.SA", "NEW"],
        [
            Snapshot("BDR34.SA", currency="BRL", price=54.0, market_cap=3.1e13, average_volume=31),
            Snapshot("NEW", currency="EUR", price=10.0, market_cap=5e9, average_volume=2e6),
        ],
        {},
        1.0,
    )

    store.convert_missing({"BRL": 0.18, "EUR": 1.1})

    rows = {row.symbol: row for row in store.query(ScreenFilter()).rows}
    assert rows["BDR34.SA"].market_cap_usd is None
    assert rows["NEW"].market_cap_usd == pytest.approx(5.5e9)
