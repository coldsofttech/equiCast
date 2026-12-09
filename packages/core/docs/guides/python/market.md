# Market data, ISINs and community lists

## MarketSearch

Quotes, history, search and analytics over one vendor. The vendor calls themselves are described
in the [market guide](../../../../market/docs/guides/python.md); `MarketSearch` adds search and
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
| `snapshots(symbols)` | `list[Snapshot]` |
| `details(symbol)`, `profile(symbol)` | `InstrumentDetails` or `None`; `CompanyProfile` or `None` |
| `history(symbol)`, `intraday(symbol, interval="1h")` | `list[PriceBar]`; `IntradaySeries` |
| `quote(symbol)`, `market_open(symbol)` | `Quote` or `None`; `bool` or `None` |
| `news(symbol, days=30)`, `events(symbol)` | `list[NewsArticle]`; `list[MarketEvent]` |
| `icon(website)` | Image bytes or `None` |
| `lookup_website(symbol)`, `lookup_fund_facts(symbol)`, `lookup_history(symbol, years=1)` | The functions to pass to `ScreenerSync` |
| `cagr(symbol)` | `dict[int, float \| None]`, growth per period in years |
| `dividends(symbol, currency)` | `list[DividendPayment]` converted to `currency` |
| `stats(symbol)` | `InstrumentStats` or `None` |
| `pressure(symbol)` | `(buy, sell)` pressure or `None` |
| `clear_cache()` | Forgets cached answers and the Screener's data |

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

`equicast.market`, `equicast.screener` and `equicast.metrics` re-export the names of their packages.
Use them as the package guides describe, importing from `equicast.*` instead:

- [equicast-market](../../../../market/docs/guides/python.md): `Quote`, `PriceBar`, `Instrument`,
  `NewsArticle`, `MarketEvent` and the other result types
- [equicast-screener](../../../../screener/docs/guides/python.md): `ScreenerStore`, `ScreenerSync`,
  `ScreenFilter`, `Scope` and friends
- [equicast-metrics](../../../../metrics/docs/guides/python.md): `CAGR`, `SharpeRatio`,
  `MaxDrawdown` and the other measures
