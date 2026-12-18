# Market database

`market.db` holds vendor data once, keyed by upper-case symbol, for every user on the machine
(code in `market/_db`, `_store` and `_sync`). A background job keeps it fresh and screens read from
it, so a page never depends on the vendor being quick or reachable. Stale data is served and
refreshed, never dropped.

- Lives at `cache/shared/market/market.db` under the data folder. Nothing in it depends on a user:
  quantities, costs and anything derived from them (risk, CAGR, allocation) stay in the user
  database and are computed per request. It can be deleted; it is recreated and refilled.
- Built like the Screener's database: its own Alembic migrations, WAL, `NullPool`, a busy timeout
  (`[database]` in `market.core.toml`) and a migrate lock.
- Tables: `price_latest`, `bars_daily`, `bars_intraday` (5-minute and hourly, only for the period
  charts draw from them), `documents` (one compressed JSON per symbol and dataset: instrument,
  fundamentals, events, dividends, news), `sync_state` (`fetched_at`, coverage, failures,
  `next_due`) and `meta` (the sync's threads and `last_completed`). Icons, instrument details and
  profiles have tables of their own; an icon is shared by every symbol on the same domain. News
  thumbnails are kept in `news_images`, by a hash of their address, so a site is asked for a picture
  once: up to `max_news_stored` (1000) for `news_keep_days` (30), the oldest going first.

## The sync (`MarketSync`)

One run at a time, in a daemon thread, over every user's held and watched symbols. A run fetches
latest prices in batches, then the FX pairs the stored currencies need, then each symbol stage by
stage: recent daily bars, 5-minute bars, hourly bars, full daily bars, instrument, fundamentals,
events, dividends, news (also fund holdings, net assets and category). Symbols passed to
`request()` go first. `begin()` starts a schedule that runs whenever anything is due, checked every
`tick_seconds`.

- Bar tiers follow the charts: 5-minute bars for 7 days, hourly for 31 days, daily for all history.
  A daily top-up rewrites only the last `bars_overlap_days`; the full history is refetched every
  `bars_refetch_days` because splits and dividends change old bars.
- Each fetch records `next_due` from the dataset's freshness (`[sync]` in `market.core.toml`). A
  failure backs off (`failure_base_minutes`, doubling, up to `failure_max_hours`) so one symbol never
  blocks the rest; a rate-limit refusal pauses the run (`rate_limit_wait_seconds`).
- Only the run's thread writes, and results are saved after each step, so a stopped run resumes.
- `threads` (0 = one after another, up to the processor count) and the latest-price interval
  (`refresh_minutes`, 1 to 1440) are global, kept in `meta`.
- A search someone is waiting on comes first: `hold_for_search()` makes the sync leave one thread
  free for `search_hold_seconds`, or wait before its next fetch when it has only one thread.
- Each pass also keeps whether every market is open up to date at the price refresh rate, asking
  the vendor once per exchange. A symbol the vendor cannot find is not asked about again for
  `failure_memory_seconds` (15 minutes).
- It does not use the Screener's download slot, but the vendor limiter in
  `providers/yfinance/_pacing.py` still applies.

Readers never call the vendor; a symbol not stored yet is put first in the sync's line and left out
of the result, so a later call finds it: `quotes`, `instruments`, `icon_websites`,
`fund_categories`, `profiles`, `market_caps`, `fund_holdings`, `cagr` and `closes`.

The API owns the single sync (`equicast_api/_market_sync.py`), exposes
`GET /market/sync/status`, `POST /market/sync/refresh` and `PUT /market/sync/threads`, and the
Valuer reads the database first, then the live cache, then the vendor. History, news, events,
dividends, fund holdings and whether a market is open for the charts and instrument pages are read
from what the sync stored and fetched from the vendor only when nothing is stored yet. If the
database is busy, the fetched data is returned and stored on a later pass. Intraday prices and the
trading session can be read without waiting on the vendor, and `news_image()` and
`keep_news_image()` read and save thumbnails.
