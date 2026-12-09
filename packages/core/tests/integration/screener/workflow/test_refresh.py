from pathlib import Path

import pytest

from equicast.screener import ScreenerStore, ScreenerSync, ScreenFilter
from equicast.screener._sync._helpers import _max_threads

from .conftest import NOON, _bars, _sync


def test_a_first_refresh_builds_the_whole_screener(store: ScreenerStore) -> None:
    sync = _sync(store)

    assert sync.run() is True

    page = store.query(ScreenFilter())
    assert [row.symbol for row in page.rows] == ["MSFT", "AAPL", "SAP.DE"]
    assert page.total == 3
    assert store.query(ScreenFilter(instrument_type="ETF")).rows[0].symbol == "SPY"
    sap = next(row for row in page.rows if row.symbol == "SAP.DE")
    assert sap.market_cap_usd == pytest.approx(2e11 * 1.1)


def test_the_data_and_settings_survive_a_restart(path: Path) -> None:
    first = ScreenerStore(path)
    sync = _sync(first)
    sync.set_refresh_mode("weekly")
    sync.set_threads(min(1, _max_threads()))
    sync.run()

    reopened = ScreenerStore(path)
    again = _sync(reopened)

    assert again.refresh_mode == "weekly"
    assert again.threads == min(1, _max_threads())
    assert again.last_completed() == NOON
    assert again.is_due() is False
    assert reopened._counts() == (4, 4)


def test_clearing_forgets_the_data_but_keeps_the_settings_and_a_refresh_rebuilds_it(
    store: ScreenerStore,
) -> None:
    sync = _sync(store)
    sync.set_refresh_mode("manual")
    sync.run()

    store.clear()

    assert store._counts() == (0, 0)
    assert sync.last_completed() is None
    assert sync.refresh_mode == "manual"
    assert sync.run() is True
    assert store._counts() == (4, 4)


@pytest.mark.parametrize("threads", [0, 2])
def test_a_refresh_gives_the_same_result_on_one_thread_or_several(
    tmp_path: Path, threads: int
) -> None:
    sequential = ScreenerStore(tmp_path / "a.db")
    _sync(sequential).run()
    other = ScreenerStore(tmp_path / "b.db")
    sync = _sync(other)
    sync.set_threads(min(threads, _max_threads()))
    sync.run()

    assert other.query(ScreenFilter(size=100)) == sequential.query(ScreenFilter(size=100))


def test_websites_growth_and_trends_are_looked_up_after_the_prices(store: ScreenerStore) -> None:
    phases: list[str] = []
    holder: dict[str, ScreenerSync] = {}

    def website(symbol: str) -> str:
        phases.append(holder["sync"].status().phase)
        return f"https://{symbol.lower()}.example"

    sync = holder["sync"] = _sync(store, website=website, history=lambda symbol, years: _bars())

    assert sync.run() is True

    assert set(phases) == {"profiles"}
    rows = {row.symbol: row for row in store.query(ScreenFilter(size=100)).rows}
    assert rows["AAPL"].website == "https://aapl.example"
    assert rows["AAPL"].cagr is not None
    assert rows["AAPL"].cagr > 0
    assert len(rows["AAPL"].trend) > 10
    status = sync.status()
    assert (status.state, status.phase) == ("idle", "profiles")
    assert status.done == status.total == 4


def test_a_screen_can_narrow_by_exchange_sector_and_industry(store: ScreenerStore) -> None:
    _sync(store).run()

    assert store.exchanges("EQUITY") == [("NMS", 2), ("GER", 1)]
    assert store.sectors("EQUITY") == [("Technology", 3)]
    assert store.industries("EQUITY", "Technology") == [
        ("Consumer Electronics", 1),
        ("Software", 2),
    ]
    software = store.query(ScreenFilter(industry="Software", exchange="NMS"))
    assert [row.symbol for row in software.rows] == ["MSFT"]


def test_search_and_filters_work_on_a_refreshed_store(store: ScreenerStore) -> None:
    _sync(store).run()

    assert [row.symbol for row in store.search("micro", 5)] == ["MSFT"]
    assert [row.symbol for row in store.search("aapl", 5)] == ["AAPL"]
    cheap = store.query(ScreenFilter(price_max=250.0, sort="price", ascending=True))
    assert [row.symbol for row in cheap.rows] == ["SAP.DE", "AAPL"]
