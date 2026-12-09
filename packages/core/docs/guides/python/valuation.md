# Valuation and allocation

## Valuer

Values holdings in one currency, looking each price and rate up once.

```python
from equicast.holdings import Valuer, total_of


def quote_of(symbol):  # (price, quoted currency) or None
    quote = market.quote(symbol)
    return (quote.price, quote.currency) if quote else None


valuer = Valuer(quote_of, "GBP")
valuer.warm(h.ticker for h in session.holdings.list(isa.id))  # fetch side by side

values = [valuer.value(h) for h in session.holdings.list(isa.id)]
total = total_of(values)
print(total.cost, total.value, total.profit, total.profit_pct)
```

| Member | Returns |
|---|---|
| `Valuer(quote_of, currency)` | |
| `currency` | The user's currency, upper case |
| `warm(symbols)` | Looks prices and rates up side by side |
| `quoted_currency(symbol)` | The quoting currency, or `None` if the price is unknown |
| `price(symbol)` | Price per unit in the user's currency, or `None` |
| `value(holding)` | `Valuation` (cost if the price is unknown) |
| `position(symbol, quantity, average_price)` | `Valuation` |
| `base(holding, bought=None)`, `base_of(symbol, average_price, bought=None)` | The position in its own market currency, or `None` when that is the user's currency |

`bought` is `(shares, amount, currency)` from `session.holdings.bought()`. Without it the cost is
worked out at today's exchange rate and flagged `approximate`.

## Valuation

`Valuation(cost, value, price=None)` with `profit` (`value - cost`) and `profit_pct` (0 when the
cost is 0). `total_of(valuations)` sums several. `price` is `None` while unknown, and the value is
then the cost.

## Allocation

```python
from equicast.pies import by_group, by_sector, weighted_rates

by_sector(
    {"MSFT": 1200.0, "XOM": 800.0},
    {"MSFT": ("Technology", "Software"), "XOM": ("Energy", "Oil & Gas")},
)
# [SectorWeight(name="Technology", value=1200.0, percent=60.0, industries=[Weight(...)]), ...]

by_group(
    {"MSFT": 1200.0, "VWRL": 800.0}, {"MSFT": "Stocks", "VWRL": "ETFs"}, order=["Stocks", "ETFs"]
)
weighted_rates({"MSFT": 1200.0}, {"MSFT": {1: 0.12, 5: 0.18}}, minimum=0.5)  # {1: 0.12, 5: 0.18}
```

| Name | Notes |
|---|---|
| `Weight(name, value, percent)` | One slice |
| `SectorWeight` | A `Weight` with `industries: list[Weight]` |
| `by_sector(values, classes)` | `classes` maps symbol to `(sector, industry)` |
| `by_group(values, groups, order=None)` | `groups` maps symbol to a group name |
| `weighted_rates(values, rates, minimum=0.5)` | Blends each period's growth rate, weighted by value; a period is `None` unless enough of the value has a rate |
| `asset_class(quote_type)` | `EQUITY` gives `Stocks`; unknown gives `Unknown` |
| `cap_bands()`, `cap_band(market_cap_usd)` | Market cap band names (largest first, then `Unknown`) and the band for a value |

## Value over time

```python
from equicast.pies import Priced, build_value_series, first_trade_date

steps = history.steps(user_id, isa.id)
start = first_trade_date(steps, opening="2020-01-01")
series = build_value_series(steps, {"MSFT": Priced(keys, closes, rate_dates, rates)}, start)
for point in series:
    print(point.key, point.value, point.invested)
```

| Name | Fields or use |
|---|---|
| `Step` | `date`, `shares`, `cost`: a position after one trade |
| `Priced` | `keys` (ISO dates or times), `closes`, `rate_dates`, `rates`; empty rates mean already in the user's currency |
| `Point` | `key`, `value`, `invested` |
| `build_value_series(steps, priced, start)` | `list[Point]` from `start` on; a symbol without a price yet adds only its cost |
| `first_trade_date(steps, opening)` | The first date to chart, or `None` |
| `day_change(steps, priced)` | `(change, percent)` over the last day |
| `realised_profit(trades)` | Profit already taken |
