# Models

The results you get back. All of them import from `equicast_market`, for example
`from equicast_market import Quote, PriceBar`.

Fields the vendor may not report are `None` (numbers) or an empty string (text), so a missing
figure is never mistaken for zero.

| Model | Fields |
|---|---|
| `Instrument` | `symbol`, `name`, `exchange`, `instrument_type`, `website` |
| `InstrumentDetails` | `symbol`, `name`, `exchange`, `quote_type`, `isin`, `tax_domicile`, `website` |
| `Quote` | `price`, `previous_close`, `currency` |
| `Snapshot` | `symbol`, `name`, `exchange`, `currency`, `price`, `change_percent`, `market_cap`, `pe_ratio`, `dividend_yield`, `average_volume`, `sector`, `industry`, and for crypto `circulating_supply`, for futures `expiry` and `open_interest` |
| `PriceBar` | `day`, `open`, `high`, `low`, `close`, `volume` |
| `IntradayBar` | `time`, `open`, `high`, `low`, `close`, `volume` |
| `IntradaySeries` | `bars`, `session_start`, `session_end` |
| `Dividend` | `date`, `amount` (in the currency the symbol is quoted in) |
| `NewsArticle` | `title`, `publisher`, `url`, `published`, `summary`, `image` |
| `CompanyProfile` | `description`, `sector`, `industry`, `website`, `address`, `country`, `region`, `employees`, `first_trade_date`, `ceos` |
| `Officer` | `name`, `role` |
| `Fundamentals` | `currency`, `price`, `market_cap`, `trailing_eps`, `trailing_pe`, `forward_pe`, `forward_eps`, `peg_ratio`, `price_to_book`, `price_to_sales`, `ev_to_ebitda`, `free_cash_flow_per_share`, `gross_margin`, `operating_margin`, `profit_margin`, `return_on_equity`, `return_on_assets`, `debt_to_equity`, `beta`, `dividend_rate`, `payout_ratio`, `dividends_last_year`, `day_low`, `day_high`, `year_low`, `year_high` |
| `FundFacts` | `family`, `category`, `expense_ratio` (percent a year, so `0.03` is 0.03%), `inception` (Unix seconds), `beta` |

## Events

`events(symbol)` returns a list of `MarketEvent`, which is one of three kinds:

| Event | Fields |
|---|---|
| `EarningsEvent` | `date`, `eps_estimate`, `reported_eps`, `surprise_pct`. Earnings not yet reported carry their expected date. |
| `RatingEvent` | `date`, `firm`, `action`, `from_grade`, `to_grade`, `price_target_action`, `prior_price_target`, `current_price_target` |
| `SplitEvent` | `date`, `ratio` |

```python
from equicast_market import EarningsEvent, RatingEvent, SplitEvent

for event in provider.events("NVDA"):
    if isinstance(event, EarningsEvent):
        print("earnings", event.date, event.eps_estimate)
    elif isinstance(event, RatingEvent):
        print("rating", event.date, event.firm, event.to_grade)
    elif isinstance(event, SplitEvent):
        print("split", event.date, event.ratio)
```

Back to the [Python guide](../python.md).
