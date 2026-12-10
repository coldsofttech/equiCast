# Python guide

`equicast.screener` keeps a local copy of market figures that you can filter, sort and search.
`ScreenerStore` reads it and `ScreenerSync` keeps it up to date.

```python
from pathlib import Path

from equicast.market.providers import Provider, create_provider
from equicast.screener import ScreenerStore, ScreenerSync, ScreenFilter

provider = create_provider(Provider.YAHOO_FINANCE, Path("cache"))
store = ScreenerStore(Path("screener.db"))
sync = ScreenerSync(
    store,
    provider.snapshots,
    website=provider.website,
    history=lambda symbol, years: provider.history(symbol),
    fund_facts=provider.fund_facts,
)
sync.run()  # the first run covers every listed security, so it takes a long time

page = store.query(ScreenFilter(region="us", sector="Technology", market_cap_min=1e10))
for row in page.rows:
    print(row.symbol, row.name, row.price, row.market_cap_usd)
```

## Installation

The Screener is part of `equicast`: `pip install equicast`. It needs Python 3.14 or newer.

## Refreshing

`ScreenerSync(store, snapshots, ...)` takes the functions that fetch data. Only `snapshots` is
required.

| Argument | What it does |
| --- | --- |
| `snapshots(symbols)` | Prices and figures for a batch of symbols |
| `website(symbol)` | A security's website |
| `history(symbol, years)` | Price bars, used for growth, volatility and the trend |
| `growth(bars, years)` | Gives `(growth rate, volatility)` of a history; without it neither is worked out. Core's `equicast.metrics` supplies the maths: `lambda bars, years: (CAGR(years).calculate(bars), AnnualizedVolatility().calculate(bars))` |
| `fund_facts(symbol)` | Family, category, cost, launch date and beta |
| `listings()` | The securities to cover, instead of the shipped ones |
| `scope()` | Which securities get the website, history and fund lookups |

| Call | What it does |
| --- | --- |
| `run(force=False)` | Refresh now and wait; `True` if it finished |
| `start(force=False, lookups_only=False)` | Refresh in the background |
| `start_if_due()` | Start only if the refresh mode says it is time |
| `stop(wait=None)` | Stop after the current batch |
| `status()` | A `SyncStatus`: state, phase, progress and any error |
| `set_refresh_mode(mode)` | `daily` (default), `weekly` or `manual` |
| `set_threads(count)` | Requests at once; `0` (default) is one after another |
| `restart_if_recreated()` | Refresh again if the database file was deleted |
| `lookup_speed()` | Securities looked up per second, if known |
| `checkpoint()` | Tidy the database file, for example on exit |

A failed refresh is reported by `status()` with `state == "failed"` and an `error`.

## Screening

`store.query(ScreenFilter(...))` returns a `ScreenerPage` with `rows` and the `total` number of
matches. A filter left unset is not applied.

| Group | Filters |
| --- | --- |
| Kind | `instrument_type`: `EQUITY` (default), `ETF`, `MUTUALFUND`, `INDEX`, `CURRENCY`, `FUTURE`, `CRYPTOCURRENCY` |
| Where | `region`, `exchange`, `sector`, `industry`, `symbols`, `text` |
| Figures | `market_cap_min`/`max` (US dollars), `price_min`/`max`, `change_min`/`max`, `pe_max`, `dividend_yield_min`, `cagr_min`, `volume_min`, `beta_max`, `volatility_max` |
| Funds | `fund_family`, `fund_category`, `expense_ratio_max`, `fund_age_min` |
| Currencies | `base_currency`, `quote_currency` |
| Crypto | `volume_24h_min`, `circulating_supply_min` |
| Futures | `expires_within_days`, `open_interest_min` |
| Other | `include_duplicates`, `scope` |

- **Charted stocks:** `store.charted(market_cap_min)` returns the stocks of that size or more whose
  chart is downloaded, each company once.
- **Sorting:** `sort` is `market_cap` (default), `price`, `change`, `dividend_yield`, `cagr`,
  `volume`, `volatility`,
  `expiry`, `symbol` or `name`. Set `ascending=True` to reverse the default order.
- **Valid values:** `INSTRUMENT_TYPES` and `SORT_FIELDS` list every type and sort field a filter
  accepts, in order, so an application can offer them without repeating them. Any other value
  raises `InvalidTypeError` or `InvalidSortError`.
- **Paging:** `offset` and `size` (default 25, at most 100).
- **Search:** `store.search("micro", 5)` matches part of a symbol or name, best match first.
- **Values to filter by:** `exchanges`, `sectors`, `industries`, `families` and `categories` return
  each value for a type with how many securities have it.

## Scopes

Prices are fetched for every security. A `Scope` limits the slower lookups to the ones you care
about.

```python
from equicast.screener import Scope, ScopeRule

scope = Scope(
    rules=(ScopeRule("sector", ("Technology",)), ScopeRule("tickers", ("SHEL.L",))),
    limit=500,
)
print(store.scope_impact(scope).in_scope)
```

- A security is in scope if any rule matches. Fields are `type`, `region`, `exchange`, `sector`,
  `industry` and `tickers`.
- `limit` keeps the largest stocks, ETFs and funds by market cap. Named tickers are always kept.
- `growth_years` (1 to 10) sets how far back growth and the trend reach.
- `Scope(everything=True)` covers all securities.
- `store.scope_options()` lists the values each field can take.
- `store.scope_symbols(scope, ready_only=False)` returns the symbols a scope covers, or `None` when it
  covers every security. `ready_only=True` keeps only those whose lookups are done. It raises
  `InvalidScopeError` for a rule with an unknown field or no values.
- `store.shorten_growth(years)` cuts the growth and chart kept for securities that reach back
  further than `years` years. Call it when a scope's `growth_years` is lowered.

Pass it to the refresh as `scope=lambda: scope`, or to a screen as `ScreenFilter(scope=scope)`.

## Errors

Everything raised is a `ScreenerError`. A screen or setting that isn't offered raises a
`ScreenerInputError`, which is also a `ValueError`. A database that can't be opened or read raises a
`ScreenerDatabaseError`.

```python
from equicast.errors import ScreenerInputError

try:
    store.query(ScreenFilter(size=1000))
except ScreenerInputError as error:
    print(error)
```
