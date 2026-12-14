# Market data, ISINs and community lists

## MarketSearch

Quotes, history, search and analytics over one vendor. The vendor calls themselves are described
in the [market guide](market-providers.md); `MarketSearch` adds search and
analytics on top.

```python
from pathlib import Path

from equicast.market import MarketSearch, Provider

market = MarketSearch.for_provider(Provider.YAHOO_FINANCE, Path("cache"))
market.search("microsoft")  # list[Instrument]
market.quote("MSFT")  # Quote or None
market.history("MSFT")  # list[PriceBar]
market.cagr("MSFT")  # {years: rate or None}
```

| Method | Returns |
|---|---|
| `for_provider(provider, cache_directory, local=None)` | A search over the vendor, answers cached on disk; `local` is a `ScreenerStore` for fallback |
| `search(query, limit=...)` | `list[Instrument]` |
| `quick_search(query, limit=5)` | `list[Instrument]` for many queries at once, such as the ISINs of an import. Safe to call from several threads; no websites; raises `MarketDataError` if the vendor cannot be reached |
| `snapshots(symbols)` | `list[Snapshot]` |
| `details(symbol)`, `profile(symbol)` | `InstrumentDetails` or `None`; `CompanyProfile` or `None` |
| `history(symbol)`, `intraday(symbol, interval="1h")` | `list[PriceBar]`; `IntradaySeries` |
| `quote(symbol)`, `market_open(symbol)` | `Quote` or `None`; `bool` or `None` |
| `news(symbol, days=30)`, `events(symbol)` | `list[NewsArticle]`; `list[MarketEvent]` |
| `ex_dividend(symbol)` | The declared ex-dividend date as `YYYY-MM-DD`, or `""`; kept for a day |
| `fund_holdings(symbol)` | [`FundHoldings`](market-models.md#fund-holdings) or `None` |
| `icon(website)` | Image bytes or `None` |
| `lookup_website(symbol)`, `lookup_fund_facts(symbol)`, `lookup_history(symbol, years=1)` | The functions to pass to `ScreenerSync` |
| `cagr(symbol)` | `dict[int, float \| None]`, growth per period in years |
| `dividends(symbol, currency)` | `list[DividendPayment]` converted to `currency` |
| `stats(symbol)` | `InstrumentStats` or `None` |
| `pressure(symbol)` | `(buy, sell)` pressure or `None` |
| `clear_cache()` | Forgets cached answers and the Screener's data |

## Workspace

One user's downloaded data kept together under a root folder. `Workspace` decides the folder names
inside it, so an application never builds a path. Everything in it can be downloaded again.

```python
from equicast import Workspace
from equicast.market import Provider

workspace = Workspace.for_user(session.profile.guid())
store = workspace.screener_store()  # ScreenerStore, same instance every call
market = workspace.market_search(Provider.YAHOO_FINANCE)  # MarketSearch using that store
```

| Method | Returns |
|---|---|
| `Workspace.for_user(guid)` | The workspace of the user with that GUID, in the app's data folder; `ValidationError` if the GUID is not one plain folder name |
| `Workspace.shared()` | The workspace for what belongs to no user, such as company icons |
| `Workspace(root)` | A workspace under any folder; nothing is created until a method is called |
| `screener_store()` | The Screener's `ScreenerStore`, kept in `<root>/screener/cache.db`; the same one every call |
| `delete()` | Deletes the workspace's folder (a missing one is fine) and forgets the store and searches, so it starts empty; `OSError` if a file is in use |
| `market_search(provider)` | A `MarketSearch` caching under `<root>/market/` and falling back on the same store; one per vendor |

Both methods are safe to call from several threads. An uninstalled vendor extra raises `ImportError`.

`Provider` has `YAHOO_FINANCE = "yahoo_finance"`. An uninstalled vendor extra raises
`ImportError`; vendor problems raise `MarketDataError` or `RateLimitError`.

## ISINs

```python
from equicast import IsinStore, IsinSource

isins = IsinStore(Path("equicast.db"))
found = isins.resolve(user_id, "VWRL", "LSE", provider_isin="IE00B3RBWM25")
if found:
    print(found.isin, found.source)  # IsinSource.USER, COMMUNITY or PROVIDER

isins.set_override(user_id, "VWRL", "LSE", "ie00b3rbwm25")  # returns "IE00B3RBWM25"
isins.clear_override(user_id, "VWRL", "LSE")  # True if there was one
isins.refresh_community()  # True if a newer list was stored
url = isins.report_url("VWRL", name="Vanguard FTSE All-World", exchange="LSE")
```

Order of lookup: the user's own override, the community list, then `provider_isin`. `resolve`
returns `None` if nobody knows it. An invalid ticker, exchange or ISIN raises `ValidationError`.
`report_url` is also available as a function, `equicast.report_url`.

## TickerMapper

Maps broker tickers to market symbols and keeps the user's saved mappings. `session.imports` uses
it; call it directly to manage the saved list.

```python
from equicast import TickerMapper

mapper = TickerMapper(Path("equicast.db"))
mapper.mappings(user_id, query="vw")  # list[TickerMappingRow]
mapper.update(user_id, mapping_id, "VWRL.L")  # raises UnknownTickerMappingError
mapper.delete(user_id, mapping_id)
```

`resolve(user_id, source, wanted, search=None, *, suggest=True)` returns an `ImportInstrument` per
distinct `(ticker, isin, currency)`. Its `match` says how the symbol was found: from a saved
mapping, an ISIN lookup, the ticker itself, or not at all.

## Community lists

Lists the community adds to, shipped with a copy that is used until the first successful fetch.

```python
from equicast.community import CommunityTickers, ticker_request_url

tickers = CommunityTickers()
tickers.refresh_and_apply()  # fetch, then give the Screener the tickers
link = ticker_request_url("VWRL", "ETF")  # a prefilled GitHub issue for a missing ticker
```

| Name | Use |
|---|---|
| `CommunityTickers` | `items()`, `refresh()`, `apply()`, `refresh_and_apply()` |
| `CommunityFundFamilies`, `CommunityIndexProviders` | `items()`, `refresh()` |
| `CommunityIsinList` | `items()`, `refresh()`, `lookup(ticker, exchange="")` |
| `ticker_request_url(query, instrument_type="")`, `isin_report_url(...)` | Prefilled GitHub issue links |

A failed `refresh()` never discards what was stored; it returns `False`.

## Re-exported packages

`equicast.market` and `equicast.screener` re-export the names of their packages.
Use them as the package guides describe, importing from `equicast.*` instead:

- [providers](market-providers.md), [caching](market-caching.md) and [models](market-models.md): `Quote`, `PriceBar`, `Instrument`,
  `NewsArticle`, `MarketEvent` and the other result types
- [equicast.screener](screener.md): `ScreenerStore`, `ScreenerSync`,
  `ScreenFilter`, `Scope`, and `INSTRUMENT_TYPES` and `SORT_FIELDS`, the types and sort fields a
  filter accepts
The growth and risk measures live in core itself: see [metrics](metrics.md)
