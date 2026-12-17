# Market database

How the shared market database and its sync job are put together. Code is in
`equicast/market/_db`, `_store` and `_sync`.

## Why

Screens used to ask the vendor for prices while a page loaded, and each user kept their own copy.
`market.db` holds vendor data once, keyed by symbol, for every user on the machine. A background job
keeps it fresh and the screens read from it, so a page does not depend on the vendor being quick or
reachable.

## The file

- Location: `cache/shared/market/market.db` under the app's data folder (`paths.core.toml`).
- Nothing in it depends on a user. Quantities, costs and anything derived from them (risk, CAGR,
  allocation) stay in the user database and are computed per request from the stored per-symbol data.
- It can be deleted at any time. `_MarketDatabase.ensure()` recreates it and the sync refills it.
- Built like the Screener's database: its own Alembic migrations, WAL, `NullPool`, a busy timeout
  (`[database]` in `market.core.toml`) and a migrate lock.

| Table | Holds |
|---|---|
| `price_latest` | latest price, currency, previous close and when the vendor reported it (`as_of`) |
| `bars_daily` | one row per symbol and day (days since 1970 as an integer, no row id); drives 3M and longer charts |
| `bars_intraday` | 5-minute and hourly bars, kept only for the period the charts draw from them |
| `documents` | one zlib-compressed JSON document per symbol and dataset: instrument, fundamentals, events, dividends, news |
| `sync_state` | per symbol and dataset: `fetched_at`, coverage, failure count, `next_due` |
| `meta` | the sync's settings (threads) and `last_completed` |

Symbols are stored in upper case. Stale data is served and refreshed in the background, never dropped.

## The sync (`MarketSync`)

One run at a time, in a daemon thread. Scope is supplied by the application: every user's held and
watched symbols. Order within a run:

1. Latest prices, in batches (`price_batch`), then the FX pairs the stored currencies need for each
   user's base currency.
2. Per symbol and dataset, stage by stage: recent daily bars, 5-minute bars, hourly bars, full daily
   bars, instrument, fundamentals, events, dividends, news. Symbols passed to `request()` go first.

### Bars

The tiers follow what the price chart draws (1D and 1W from 5-minute bars, 1M from hourly bars,
everything longer from daily bars), so the store holds no finer bars than a chart can show:

- 5-minute bars: the last 7 days (`intraday_5m_days`), fetched every 15 minutes.
- Hourly bars: the last 31 days (`intraday_1h_days`), fetched every hour.
- Daily bars: all history. The daily top-up rewrites only the last `bars_overlap_days` before the
  newest stored day; the full history is fetched again every `bars_refetch_days` because splits and
  dividends can change old bars.

Intraday bars that fall out of their tier are deleted on each save. The vendor only offers last-N-years
windows for daily bars, so a top-up still downloads the recent window but writes just the new days.

Each fetch records `next_due` from the dataset's freshness (`[sync]` in `market.core.toml`). A
failure records a back-off (`failure_base_minutes`, doubling, up to `failure_max_hours`), so one
symbol never blocks the rest. A rate-limit refusal pauses the run (`rate_limit_wait_seconds`). Only
the run's thread writes, and results are saved after each step, so a stopped run resumes where it
left off. `threads` (0 = one after another, up to the processor count) is kept in `meta` and is
global.

The latest-price interval (`refresh_minutes`, 1 to 1440) is global, kept in `meta`. The first time it
is read it starts from the shortest interval any user had chosen, and changing it makes prices due
within that many minutes. The old per-user setting is ignored.

`begin()` starts a schedule that starts a run whenever anything is due, checked every
`tick_seconds`. `quotes(symbols)` reads stored prices without calling the vendor.

The sync does not use the Screener's download slot, which is held for a whole Screener run. The
vendor limiter in `providers/yfinance/_pacing.py` still applies to every call.

## In the API

- `equicast_api/_market_sync.py` owns the single sync, its start and stop, and `stored_quotes`.
- The Valuer's lookups (`_accounts/_valuation.py`) read the database first, then the live cache,
  then the vendor, which only a symbol not yet synced reaches.
- Adding a holding and committing an import call `request_market_sync`.
- `GET /market/sync/status`, `POST /market/sync/refresh`, `PUT /market/sync/threads`.

## Still on the old cache

`market/_cache` (now a table in market.db) still serves history, details, news and the other datasets for
the charts and instrument pages. Moving them onto `market.db` is a later step.
