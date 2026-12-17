"""The steps of one sync run: batched prices, the FX pairs they need, then each dataset."""

from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from equicast.market._sync._datasets import _DATASETS, _LANES, _fetch, _save
from equicast.market._sync._settings import _intervals, _minor_majors, _settings

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market._models import Quote
    from equicast.market._provider import MarketDataProvider
    from equicast.market._store import _MarketStore


def _later(delta: timedelta) -> str:
    return (datetime.now(UTC) + delta).isoformat(timespec="seconds")


def _as_of(price_time: float | None) -> str:
    moment = datetime.fromtimestamp(price_time, UTC) if price_time else datetime.now(UTC)
    return moment.isoformat(timespec="seconds")


class _Steps:
    """Does the fetching and storing; :class:`MarketSync` decides when and on which thread."""

    _store: _MarketStore
    _provider: MarketDataProvider
    _stop: threading.Event
    _bases: Callable[[], set[str]]

    @property
    def refresh_minutes(self) -> int:
        """Return the minutes between price refreshes."""
        raise NotImplementedError

    @property
    def threads(self) -> int:
        """Return how many fetches run at once."""
        raise NotImplementedError

    def _init_steps(self) -> None:
        self._done = 0
        self._count_lock = threading.Lock()
        self._total = 0
        self._limited = False

    def _backoff(self, failures: int) -> str:
        s = _settings()
        wait = timedelta(minutes=s["failure_base_minutes"]) * 2 ** min(failures, 10)
        return _later(min(wait, timedelta(hours=s["failure_max_hours"])))

    def _pending(self, symbols: list[str]) -> list[tuple[str, str]]:
        """Return the ``(symbol, dataset)`` pairs that are due now, in fill order."""
        states = self._store._states(symbols)
        now = _later(timedelta())

        def due(pair: tuple[str, str]) -> bool:
            st = states.get(pair)
            return st is None or st[2] is None or st[2] <= now

        prices = [(s, "price") for s in symbols if due((s, "price"))]
        rest = [(s, d) for d in _DATASETS for s in symbols if due((s, d))]
        return prices + rest

    def _price_step(self, symbols: list[str]) -> None:
        """Price many symbols per vendor request and store them."""
        from equicast.errors import MarketDataError, RateLimitError

        size, fresh = _settings()["price_batch"], _intervals(self.refresh_minutes)["price"]
        states = self._store._states(symbols)
        for start in range(0, len(symbols), size):
            if self._stop.is_set():
                return
            chunk = symbols[start : start + size]
            try:
                snapshots = {s.symbol.upper(): s for s in self._provider.snapshots(chunk)}
            except RateLimitError:
                self._pause()
                continue
            except MarketDataError:
                snapshots = {}
            found = {}
            for symbol in chunk:
                snap = snapshots.get(symbol.upper())
                if snap is not None and snap.price is not None:
                    found[symbol] = (_quote_of(snap), _as_of(snap.price_time))
                    self._store._succeeded(symbol, "price", _later(fresh))
                else:
                    failures = states.get((symbol, "price"), (None, 0, None))[1]
                    self._store._failed(symbol, "price", self._backoff(failures))
            self._store._save_prices(found)
            self._done += len(chunk)

    def _fx_pairs(self, symbols: list[str]) -> list[str]:
        """Return the FX pairs needed to value the stored prices in each user's currency."""
        majors = _minor_majors()
        quoted = {p.currency for p in self._store._prices(symbols).values() if p.currency}
        quoted = {majors.get(c, c) for c in quoted}
        return sorted(f"{m}{b}=X" for m in quoted for b in self._bases() if m != b)

    def _workers(self, stage: tuple[str, ...]) -> int:
        """Return how many fetches of a stage run at once: the threads, up to the stage's cap."""
        if self.threads == 0:
            return 0
        caps = _settings()["worker_cap"]
        return int(min([self.threads, *(caps[d] for d in stage if d in caps)]))

    def _datasets_step(self, symbols: list[str]) -> None:
        """Fetch what is due of every dataset for ``symbols``, the lanes side by side.

        Each lane takes its stages one after the other on a thread of its own, so history is
        fetched while instrument details are. A failure in a lane is raised once all have ended.
        """
        due = {p for p in self._pending(symbols) if p[1] != "price"}
        errors: list[BaseException] = []

        def lane(stages: tuple[tuple[str, ...], ...]) -> None:
            try:
                self._lane_step(stages, symbols, due)
            except BaseException as exc:
                errors.append(exc)

        threads = [
            threading.Thread(target=lane, args=(stages,), name=f"market-sync-lane-{i}")
            for i, stages in enumerate(_LANES)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        if errors:
            raise errors[0]

    def _lane_step(
        self,
        stages: tuple[tuple[str, ...], ...],
        symbols: list[str],
        due: set[tuple[str, str]],
    ) -> None:
        """Fetch what is due of one lane's datasets for ``symbols``, one stage after the other."""
        for stage in stages:
            if self._stop.is_set():
                return
            items = [(s, d) for s in symbols for d in stage if (s, d) in due]
            size = _settings()["live_batch"]
            for start in range(0, len(items), size):
                if self._stop.is_set():
                    return
                # The threads setting is read again for every batch, so a change applies live.
                self._dataset_step(items[start : start + size], self._workers(stage))

    def _dataset_step(self, items: list[tuple[str, str]], workers: int) -> None:
        """Fetch each ``(symbol, dataset)`` pair, on ``workers`` threads, and store the results."""
        from equicast.errors import RateLimitError
        from equicast.screener._sync._fetching import _fetch_each

        intervals = _intervals()
        states = self._store._states(list({s for s, _ in items}))

        def work(pair: tuple[str, str]) -> object:
            if self._stop.is_set():
                return _Skipped()
            try:
                return _fetch(self._provider, *pair, self._store)
            except Exception as exc:
                return exc

        for pair, result in _fetch_each(work, items, workers):
            symbol, dataset = pair
            if isinstance(result, _Skipped):
                continue
            if isinstance(result, RateLimitError):
                self._pause()
            elif isinstance(result, Exception):
                failures = states.get(pair, (None, 0, None))[1]
                self._store._failed(symbol, dataset, self._backoff(failures))
            else:
                oldest, newest = _save(self._store, symbol, dataset, result)
                self._store._succeeded(symbol, dataset, _later(intervals[dataset]), oldest, newest)
            with self._count_lock:
                self._done += 1
            if self._stop.is_set():
                break

    def _pause(self) -> None:
        """Wait out a rate-limit refusal, unless told to stop."""
        self._limited = True
        self._stop.wait(_settings()["rate_limit_wait_seconds"])
        self._limited = False


class _Skipped:
    """Marks an item that was not fetched because the run was stopped."""


def _quote_of(snapshot: Any) -> Quote:
    """Return the snapshot's price as a quote, working out the previous close from the change."""
    from equicast.market._models import Quote

    price, percent = snapshot.price, snapshot.change_percent
    previous = price / (1 + percent / 100) if percent is not None and percent > -100 else None
    return Quote(price=price, previous_close=previous, currency=snapshot.currency)
