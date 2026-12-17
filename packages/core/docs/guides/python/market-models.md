# Models

The results you get back. All of them import from `equicast.market`, for example
`from equicast.market import Quote, PriceBar`.

Fields the vendor may not report are `None` (numbers) or an empty string (text), so a missing
figure is never mistaken for zero.

| Model | Fields |
|---|---|
| `Instrument` | `symbol`, `name`, `exchange`, `instrument_type`, `website` |
| `InstrumentDetails` | `symbol`, `name`, `exchange`, `quote_type`, `isin`, `tax_domicile`, `website`, `market_cap` (net assets for a fund; `None` if the vendor has none) |
| `Quote` | `price`, `previous_close`, `currency` |
| `Snapshot` | `symbol`, `name`, `exchange`, `currency`, `price`, `change_percent`, `market_cap`, `pe_ratio`, `dividend_yield`, `average_volume`, `sector`, `industry`, `quote_type` (the vendor's kind of instrument, such as `EQUITY` or `ETF`, or empty), and for crypto `circulating_supply`, for futures `expiry` and `open_interest` |
| `PriceBar` | `day`, `open`, `high`, `low`, `close`, `volume` |
| `IntradayBar` | `time`, `open`, `high`, `low`, `close`, `volume` |
| `IntradaySeries` | `bars`, `session_start`, `session_end` |
| `Dividend` | `date`, `amount` (in the currency the symbol is quoted in) |
| `NewsArticle` | `title`, `publisher`, `url`, `published`, `summary`, `image` |
| `CompanyProfile` | `description`, `sector`, `industry`, `website`, `address`, `country`, `region`, `employees`, `first_trade_date`, `ceos` |
| `Officer` | `name`, `role` |
| `Fundamentals` | `currency`, `price`, `market_cap`, `trailing_eps`, `trailing_pe`, `forward_pe`, `forward_eps`, `peg_ratio`, `price_to_book`, `price_to_sales`, `ev_to_ebitda`, `free_cash_flow_per_share`, `gross_margin`, `operating_margin`, `profit_margin`, `return_on_equity`, `return_on_assets`, `debt_to_equity`, `beta`, `dividend_rate`, `payout_ratio`, `dividends_last_year`, `day_low`, `day_high`, `year_low`, `year_high` |
| `FundFacts` | `family`, `category`, `expense_ratio` (percent a year, so `0.03` is 0.03%), `inception` (Unix seconds), `beta` |
| `FundHoldings` | `top_holdings`, `sector_weights`, `asset_allocation`, `as_of` |
| `FundHolding` | `symbol`, `name`, `weight` |
| `SectorWeight` | `sector`, `weight` |
| `AssetAllocation` | `stocks`, `bonds`, `cash`, `other` |

## Fund holdings

`fund_holdings(symbol)` says what an ETF or mutual fund holds. It returns `None` for anything that
isn't a fund, or one the vendor has no figures for. `as_of` is the date the vendor says the figures
were taken, or `None`.

```python
holdings = provider.fund_holdings("VOO")
if holdings:
    for holding in holdings.top_holdings:  # largest first
        print(holding.symbol, holding.name, holding.weight)
    for sector in holdings.sector_weights:  # largest first
        print(sector.sector, sector.weight)
    if holdings.asset_allocation:
        print(holdings.asset_allocation.stocks, holdings.asset_allocation.bonds)
```

- Every weight is a percentage of the fund, so `7.1` is 7.1%.
- Any part may be missing: the two lists are then empty and `asset_allocation` is `None`.
- A holding's `symbol` is empty if the vendor gives none.
- `as_of` is the date the vendor gives for the figures. Yahoo Finance gives none, so it is `None`.

`equicast.market.SectorWeight` is a fund's sector split. It is not the `SectorWeight` used in
[valuation and allocation](valuation.md).

Sector and industry names are Yahoo Finance's own, in its Morningstar-style scheme, not GICS. A
fund's sectors are mapped to the same names as stock sectors, so both appear under one label in a
chart. A sector Yahoo adds that is not mapped is kept under a readable name and logged once.

## Events

`events(symbol)` returns a list of `MarketEvent`, which is one of three kinds:

| Event | Fields |
|---|---|
| `EarningsEvent` | `date`, `eps_estimate`, `reported_eps`, `surprise_pct`. Earnings not yet reported carry their expected date. |
| `RatingEvent` | `date`, `firm`, `action`, `from_grade`, `to_grade`, `price_target_action`, `prior_price_target`, `current_price_target` |
| `SplitEvent` | `date`, `ratio` |

```python
from equicast.market import EarningsEvent, RatingEvent, SplitEvent

for event in provider.events("NVDA"):
    if isinstance(event, EarningsEvent):
        print("earnings", event.date, event.eps_estimate)
    elif isinstance(event, RatingEvent):
        print("rating", event.date, event.firm, event.to_grade)
    elif isinstance(event, SplitEvent):
        print("split", event.date, event.ratio)
```

Back to the [Python guide](../python.md).
