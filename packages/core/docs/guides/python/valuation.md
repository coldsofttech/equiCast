# Valuation and allocation

## Valuer

Values holdings in one currency, looking each price and rate up once.

```python
from equicast.holdings import Valuer, total_of


def quote_of(symbol):  # (price, quoted currency) or None
    quote = market.quote(symbol)
    return (quote.price, quote.currency) if quote else None


def quotes_of(symbols):  # {symbol: (price, quoted currency)}, leaving out any it cannot price
    return {
        s.symbol: (s.price, s.currency) for s in market.snapshots(symbols) if s.price is not None
    }


valuer = Valuer(quote_of, "GBP", quotes_of)  # quotes_of is optional
valuer.warm(h.ticker for h in session.holdings.list(isa.id))  # one request per batch

values = [valuer.value(h) for h in session.holdings.list(isa.id)]
total = total_of(values)
print(total.cost, total.value, total.profit, total.profit_pct)
```

| Member | Returns |
|---|---|
| `Valuer(quote_of, currency, quotes_of=None)` | |
| `currency` | The user's currency, upper case |
| `warm(symbols)` | Looks prices and rates up: in batches of `batch_size` (100, in `market.core.toml`) when `quotes_of` is given, otherwise side by side one at a time. A symbol the batch leaves out stays unpriced |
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

## Looking through funds

`diversify` splits what is held into the sectors it is really in, looking inside ETFs and mutual
funds.

```python
from equicast import diversify

values = {"MSFT": 1200.0, "VWRL.L": 800.0, "XYZ": None}  # None: no known price
result = diversify(values, market)
for sector in result.sectors:
    print(sector.name, sector.percent)
print(result.buckets, result.unclassified, result.coverage)
```

| Name | Fields or use |
|---|---|
| `diversify(values, market)` | `values` maps symbol to its worth; `market` is a `MarketSearch`. Vendor failures never raise |
| `Diversification` | `total`, `sectors`, `buckets`, `unclassified`, `coverage`, `contributions`, `names` (each holding's full name by symbol, if known), `as_of`, `stale` |
| `Contribution` | `symbol`, `sector`, `industry`, `value`, `via_fund`: what one holding puts into one sector. `symbol` is the fund itself when `via_fund`, and `industry` is then empty |
| `Unclassified` | `symbol`, `value` (`None` without a price), `reason` |
| `Coverage` | `direct`, `funds`, `non_equity`, `unclassified`, each a percentage of `total` |

The reason is `no_price`, `no_data` or `unavailable` (the vendor could not be reached).

`as_of` is the date of the oldest fund figures used, or `None` if no date is known. `stale` is `True`
when that date is more than 90 days old.

How holdings are classified:

| Holding | Counts as |
|---|---|
| Share with a sector | That sector and industry |
| ETF or mutual fund | Its sector weights applied to its stock part, with the industry `Via funds`; bonds, cash and other to their buckets |
| Crypto and futures | `Other assets` |
| Currency | `Cash` |

- Sector percentages are of the value classified into sectors. Bucket percentages are of `total`.
- The sectors, buckets and unclassified values add up to `total`.
- A fund whose sector or asset weights total under 100% puts the rest in `Other assets`; over 100%,
  they are scaled down.
- A fund with sector weights but no asset allocation counts as all stock.
- A symbol worth nothing is left out.

## Concentration

```python
from equicast import concentrate, rounded_percents

measure = concentrate(result)  # result from diversify
print(measure.label, measure.groups, measure.largest_name, measure.largest, measure.coverage)
shown = rounded_percents([sector.percent for sector in result.sectors])
```

| Name | Fields or use |
|---|---|
| `concentrate(found)` | `Concentration` of the sectors. Non-equity and unclassified value are left out |
| `Concentration` | `groups`, `largest`, `largest_name`, `coverage` (percentage of `total` the sectors cover), `label` (`None` without sectors) |
| `label_for(largest, groups)` | The label for a largest weight and a number of groups, or `None` for no groups |
| `rounded_percents(percents, digits=None)` | Rounds for display so the values still add up to their total. `digits` defaults to 1 |

| Label | When |
|---|---|
| `Concentrated` | The largest is 40% or more, or there are fewer than 3 groups |
| `Well spread` | The largest is under 25% and there are at least 6 groups |
| `Moderate` | Anything else |

The labels are guidance, not advice. Pro add-ons can supply more:
[Add-ons and licensing](licensing.md).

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
