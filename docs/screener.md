# Screener

The Screener finds stocks, ETFs, mutual funds, indexes, currencies, futures and cryptocurrencies by
filtering data kept on the user's computer, so it answers at once and works without a network.

## Data

- **Universe**: every security in the shipped and community ticker lists (see `tickers.md`).
- **Store**: `equicast_screener.ScreenerStore`, a SQLite file (`cache/screener.db` beside the app's
  database). It holds each security's description and the figures last fetched: price, day change,
  market cap (as quoted and in US dollars), P/E and dividend yield. Everything in it can be fetched
  again, so deleting the file only means the next refresh starts from scratch.
- **Dollar market caps**: sizes are compared in US dollars, using the rate of each currency's pair
  against the dollar (`GBPUSD=X`). A listing quoted in pence (`GBp`, `GBX`) has its market cap in
  pounds, so the pound's rate applies.
- **Hidden rows**: a security the vendor has no price for is not shown, and is tried again after
  `retry_unknown_days`.

## Refresh

`equicast.ScreenerSync` runs the refresh in a background thread, never twice at once.

1. Add new tickers to the store, update those already there and drop those no longer listed.
2. Fetch the rates for the currencies in use.
3. Fetch the securities with no figures, or figures older than `row_fresh_hours`, `batch_size` (1000)
   at a time with one request per batch (`equicast_market` `snapshots`, the vendor's batch quote).
   Each batch is saved as it arrives, so a refresh can stop at any point and carry on later.
   Every fetch stores the price and the day change. The market cap, P/E, dividend yield and average
   volume are stored only when older than `fundamentals_fresh_days` (7), so most days they are left
   as they were. The name, exchange, currency, sector and industry come in the same request and are
   taken from the vendor the same way, every `profile_fresh_days` (30), and from then on the shipped listing no longer overrides them.
4. Convert any market cap that was missing a rate, then record when the refresh finished.
5. Look up (for the securities in the user's scope, see `screener-scope.md`) the website of every stock, ETF and fund that has none or one older than
   `profile_fresh_days` (30) and the one-year growth (CAGR, from about a year of prices, with
   `equicast-metrics`) of every security (all seven kinds) with none or older than `cagr_fresh_days`
   (7), the largest first. Each is one light request, not held to the vendor's one-a-second pace, so
   the `threads` setting applies. Nothing is capped: a refresh does all that are due, saving as it
   goes. It stops for this refresh after `lookup_max_failures` (20) failures in a row, and the rest
   wait for the next.

A vendor error stops the refresh and is shown as its status; what was stored stays.

**Threads.** The `threads` setting (0 to the number of processors, kept in the store, chosen in the app
settings) is how many requests to the vendor run at once in each step: the price batches, the sector
lookups and the growth lookups. 0, the default, is one after another. Only the refresh itself saves to
the store, so writes are never concurrent. The steps still run in order.

**When it runs** is the refresh mode, chosen in Settings and kept in the store (it belongs to the
computer, not to a user): `daily` (the default) refreshes once, the first time the app starts each
day; `weekly` once a week; `manual` only on **Refresh now**. The desktop app checks at start, after
the community lists have been fetched (`equicast_desktop.app`). All the numbers are in
`config/sync.screener.toml`.

## API

All under `/api/v1/market`:

| Route | Purpose |
|---|---|
| `GET /screener` | A page of matches: `type`, `region`, `exchange`, `q`, size, price, day change, P/E, yield, sort and paging. |
| `GET /screener/exchanges` | The exchanges that have instruments of a `type` (and `region`), largest first. |
| `GET /screener/status` | `state` (`idle`, `running`, `failed`), progress, when it last finished and the refresh mode. |
| `POST /screener/refresh` | Start a refresh now (`409` if one is running). |
| `POST /screener/reset` | Stop any refresh, clear this user's Screener data, and download it again for their scope. |
| `PUT /screener/refresh-mode` | Choose `daily`, `weekly` or `manual`. |
| `GET/PUT /screener/scope`, `GET /screener/scope/options`, `POST /screener/scope/preview` | Which securities get their second-step lookups; see `screener-scope.md`. These are served under `/users/{user_id}/market`. |
| `GET /ticker-request?q=` | A prefilled GitHub issue for a missing ticker (optional `type`). |

## Search

Name and ticker search asks the market vendor first. When it finds nothing, or cannot be reached, it
falls back to the Screener's store. When nothing matches at all the app offers **Request this
ticker on GitHub**, which opens the prefilled `[Ticker]` issue (`templates/ticker.md.tmpl`, label `ticker-missing`) with the search
filled in; see `tickers.md` for how a request reaches the app.

## Known limits

- There is no sector or industry filter: the vendor's batch quote has neither.
- Figures are as of the last refresh, not live; the holding pages still show live prices.
