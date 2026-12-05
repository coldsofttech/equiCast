from pathlib import Path

import pytest
from equicast_market import Snapshot
from sqlalchemy import text

from equicast_screener.errors import (
    InvalidScopeError,
    ScreenerDatabaseError,
    ScreenerInputError,
)
from equicast_screener.models import Listing, Lookup, Scope, ScopeRule, ScreenFilter
from equicast_screener.store import ScreenerStore


@pytest.fixture
def store(tmp_path: Path) -> ScreenerStore:
    return ScreenerStore(tmp_path / "cache" / "screener.db")


@pytest.fixture
def stocked(store: ScreenerStore) -> ScreenerStore:
    store.sync_listings(
        [
            Listing("AAPL", "Apple Inc.", "EQUITY", exchange="NMS", region="US", currency="USD"),
            Listing("MSFT", "Microsoft", "EQUITY", exchange="NMS", region="US", currency="USD"),
            Listing("SPY", "S&P 500 ETF", "ETF", exchange="PCX", region="US", currency="USD"),
        ]
    )
    store.apply(
        ["AAPL", "MSFT", "SPY"],
        [
            Snapshot("AAPL", price=200.0, market_cap=3e12, currency="USD", sector="Tech"),
            Snapshot("MSFT", price=400.0, market_cap=3.1e12, currency="USD", sector="Tech"),
            Snapshot("SPY", price=500.0, currency="USD"),
        ],
        {"USD": 1.0},
        now=100.0,
    )
    return store


def test_the_database_is_not_opened_until_it_is_used(store: ScreenerStore, tmp_path: Path) -> None:
    assert not (tmp_path / "cache" / "screener.db").exists()

    store.counts()

    assert (tmp_path / "cache" / "screener.db").is_file()


def test_the_database_is_opened_once(store: ScreenerStore) -> None:
    store.counts()
    first = store._database

    store.counts()

    assert store._database is first


def test_a_database_error_is_reported_as_a_screener_error(store: ScreenerStore) -> None:
    with (
        pytest.raises(ScreenerDatabaseError, match="the Screener's data failed"),
        store._connect() as db,
    ):
        db.execute(text("SELECT * FROM missing_table"))


def test_other_errors_pass_through_untouched(store: ScreenerStore) -> None:
    with pytest.raises(ZeroDivisionError), store._connect():
        1 / 0  # noqa: B018


def test_changes_are_committed_when_the_block_ends(store: ScreenerStore, tmp_path: Path) -> None:
    store.set_meta("mode", "daily")

    assert ScreenerStore(tmp_path / "cache" / "screener.db").get_meta("mode") == "daily"


def test_sync_listings_returns_how_many_are_stored(store: ScreenerStore) -> None:
    assert store.sync_listings([Listing("A", "A", "EQUITY"), Listing("B", "B", "ETF")]) == 2


def test_counts_distinguish_all_from_those_with_figures(store: ScreenerStore) -> None:
    store.sync_listings([Listing("NEW", "New", "EQUITY")])

    assert store.counts() == (1, 0)


def test_counts_of_a_filled_store(stocked: ScreenerStore) -> None:
    assert stocked.counts() == (3, 3)


def test_query_returns_a_page(stocked: ScreenerStore) -> None:
    page = stocked.query(ScreenFilter())

    assert [row.symbol for row in page.rows] == ["MSFT", "AAPL"]
    assert page.total == 2


def test_query_rejects_an_invalid_screen(stocked: ScreenerStore) -> None:
    with pytest.raises(ScreenerInputError):
        stocked.query(ScreenFilter(size=0))


def test_search_finds_by_symbol_or_name(stocked: ScreenerStore) -> None:
    assert [row.symbol for row in stocked.search("micro", 5)] == ["MSFT"]


def test_groups(stocked: ScreenerStore) -> None:
    assert stocked.exchanges("EQUITY") == [("NMS", 2)]
    assert stocked.exchanges("EQUITY", "DE") == []
    assert stocked.sectors("EQUITY") == [("Tech", 2)]
    assert stocked.industries("EQUITY", "Tech") == []


def test_due_lists_symbols_not_fetched_since_the_cutoff(stocked: ScreenerStore) -> None:
    assert stocked.due(fresh_before=200.0, retry_before=0.0) == ["AAPL", "MSFT", "SPY"]
    assert stocked.due(fresh_before=200.0, retry_before=0.0, limit=1) == ["AAPL"]
    assert stocked.due(fresh_before=50.0, retry_before=0.0) == []


def test_currencies_and_conversion(stocked: ScreenerStore) -> None:
    assert stocked.currencies() == {"USD"}
    assert stocked.unconverted_currencies() == set()

    stocked.convert_missing({"USD": 1.0})

    assert stocked.unconverted_currencies() == set()


def test_mark_primary_returns_how_many_copies_there_are(stocked: ScreenerStore) -> None:
    assert stocked.mark_primary({"USD": 1.0}) == 0


def test_lookups_are_due_until_done(stocked: ScreenerStore) -> None:
    assert stocked.has_pending_lookups() is True
    due = stocked.lookups_due(50.0, 50.0)
    assert Lookup("MSFT", website=True, growth=True, sized=True, fund=True) in due

    for symbol in ("AAPL", "MSFT", "SPY"):
        stocked.set_website(symbol, f"https://{symbol}.example", 150.0)
        stocked.set_cagr(symbol, 10.0, 150.0, trend=[1.0, 2.0])
    stocked.set_fund_facts("SPY", "State Street", "Large Blend", 0.09, 7.0e8, 150.0)
    stocked.set_fund_facts("AAPL", "", "", None, None, 150.0, beta=1.2)
    stocked.set_fund_facts("MSFT", "", "", None, None, 150.0, beta=0.9)

    assert stocked.has_pending_lookups() is False
    assert stocked.lookups_due(100.0, 100.0) == []
    assert stocked.query(ScreenFilter()).rows[0].trend == (1.0, 2.0)


def test_clear_forgets_the_securities_but_not_the_settings(stocked: ScreenerStore) -> None:
    stocked.set_meta("mode", "weekly")
    stocked.set_meta("last_completed", "1")

    stocked.clear()

    assert stocked.counts() == (0, 0)
    assert stocked.get_meta("mode") == "weekly"
    assert stocked.get_meta("last_completed") is None


def test_meta_round_trip(store: ScreenerStore) -> None:
    assert store.get_meta("mode") is None

    store.set_meta("mode", "daily")

    assert store.get_meta("mode") == "daily"


def test_a_scope_is_checked_before_it_is_used(stocked: ScreenerStore) -> None:
    bad = Scope(rules=(ScopeRule("colour", ("red",)),))

    with pytest.raises(InvalidScopeError):
        stocked.scope_symbols(bad)
    with pytest.raises(InvalidScopeError):
        stocked.scope_impact(bad)


def test_the_store_reports_what_a_scope_covers(stocked: ScreenerStore) -> None:
    scope = Scope(rules=(ScopeRule("type", ("ETF",)),))

    assert stocked.scope_symbols(scope) == {"SPY"}
    assert stocked.scope_symbols(Scope(everything=True)) is None
    assert stocked.scope_impact(scope).in_scope == 1
    assert stocked.scope_options().fields["type"] == (("EQUITY", 2), ("ETF", 1))
    assert stocked.regions() == {"US"}
    assert stocked.growth_count() == 0


def test_a_chart_comes_back_with_its_shape(stocked: ScreenerStore) -> None:
    year = [100.0 + (week * 7) % 13 for week in range(52)]
    stocked.set_cagr("AAPL", 10.0, 150.0, trend=year)

    rows = {row.symbol: row for row in stocked.query(ScreenFilter()).rows}

    assert rows["AAPL"].trend == pytest.approx(year, abs=1e-3)
    assert rows["MSFT"].trend == ()


def test_clear_gives_the_space_back_to_the_disk(store: ScreenerStore, tmp_path: Path) -> None:
    store.sync_listings([Listing(f"S{n}", "x" * 200, "EQUITY") for n in range(3000)])
    store.checkpoint()
    path = tmp_path / "cache" / "screener.db"
    full = path.stat().st_size

    store.clear()

    assert path.stat().st_size < full / 2


def test_checkpoint_before_the_database_is_opened_does_nothing(
    store: ScreenerStore, tmp_path: Path
) -> None:
    store.checkpoint()

    assert not (tmp_path / "cache" / "screener.db").exists()


def test_a_failed_checkpoint_is_not_an_error(
    stocked: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError

    def busy() -> None:
        raise OperationalError("PRAGMA", {}, Exception("database is locked"))

    assert stocked._database is not None
    monkeypatch.setattr(stocked._database, "checkpoint", busy)

    stocked.checkpoint()


def _delete_cache(path: Path) -> None:
    for suffix in ("", "-wal", "-shm"):
        path.with_name(path.name + suffix).unlink(missing_ok=True)


def test_a_deleted_file_is_recreated_as_an_empty_cache(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    path = tmp_path / "cache" / "screener.db"
    assert stocked.counts() == (3, 3)
    _delete_cache(path)

    assert stocked.query(ScreenFilter()).rows == ()
    assert stocked.counts() == (0, 0)
    assert stocked.get_meta("last_completed") is None
    assert path.is_file()


def test_a_file_left_empty_by_a_reconnect_is_given_its_tables(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    path = tmp_path / "cache" / "screener.db"
    stocked.counts()
    _delete_cache(path)
    path.touch()  # what a silent reconnect leaves behind: a file with no tables

    assert stocked.counts() == (0, 0)


def test_stale_write_ahead_files_of_a_deleted_file_are_removed(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    path = tmp_path / "cache" / "screener.db"
    stocked.counts()
    path.unlink()
    wal = path.with_name(path.name + "-wal")
    wal.write_bytes(b"stale")
    path.with_name(path.name + "-shm").write_bytes(b"stale")

    assert stocked.counts() == (0, 0)
    assert not wal.exists() or wal.read_bytes() != b"stale"


def test_a_cache_deleted_after_use_can_be_filled_again(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    _delete_cache(tmp_path / "cache" / "screener.db")

    stocked.sync_listings([Listing("IBM", "IBM", "EQUITY", exchange="NYQ", region="US")])

    assert stocked.counts() == (1, 0)


def test_housekeeping_does_not_recreate_a_deleted_file(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    path = tmp_path / "cache" / "screener.db"
    stocked.counts()
    _delete_cache(path)

    stocked.checkpoint()

    assert not path.exists()


def test_the_store_says_once_that_its_file_was_recreated(
    stocked: ScreenerStore, tmp_path: Path
) -> None:
    assert stocked.take_recreated() is False
    _delete_cache(tmp_path / "cache" / "screener.db")
    stocked.counts()

    assert stocked.take_recreated() is True
    assert stocked.take_recreated() is False
