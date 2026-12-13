# Risk levels

`equicast.risk` rates a holding, pie or account on seven risk levels.

A level describes past price behaviour. It is not a regulated risk indicator and not advice.

```python
from equicast.risk import rate_holding, risk_anchor, risk_config

for level in risk_config().levels:
    print(level.level, level.name, level.description)

risk_anchor("ETF", "Large Blend").typical  # 4
risk_anchor("ETF", name="ProShares UltraShort S&P500").fixed  # True

rating = rate_holding(bars, "EQUITY", beta=1.1)  # bars: a list of equicast.market.PriceBar
print(rating.name, rating.level, rating.volatility)
```

## The levels

| Level | Name | Typically |
|---|---|---|
| 1 | Minimal | Cash, bank deposits, government bills and money-market funds |
| 2 | Very low | Short-term government and high-grade bond funds |
| 3 | Low | Investment-grade and government bond funds, cautious and balanced multi-asset funds |
| 4 | Moderate | Broad share index funds, defensive equity funds and large stable companies |
| 5 | Elevated | Most individual shares, sector funds and small companies |
| 6 | High | Volatile shares and concentrated or emerging-market funds |
| 7 | Very high | Crypto, leveraged or inverse funds, futures and speculative micro-caps |

## What you can call

| Name | What it gives you |
|---|---|
| `rate_holding(bars, quote_type, category="", name="", beta=None)` | A `RiskRating` for one holding |
| `rate_portfolio(positions)` | A `PortfolioRisk` for a pie or account, from a `RiskPosition` per holding |
| `risk_insights(found)` | The Pro composition and contributors for a `PortfolioRisk`, or `None` |
| `risk_config()` | The levels and the thresholds behind them, the same for every install |
| `risk_anchor(quote_type, category="", name="")` | A `RiskAnchor`: the typical, lowest and highest level of that kind of instrument |

`quote_type` and `category` are Yahoo Finance's, such as `"ETF"` and `"Large Blend"`. Leveraged,
inverse, crypto and money-market instruments are recognised from the category or the name.
`anchor.fixed` means the kind has a single level. `anchor.measured_only` means it has no limits,
as for currencies, indexes and funds with no known category.

## How a pie or account is rated

- Today's weights are applied to the holdings' weekly returns over the weeks they all have, in
  your base currency. Give each `RiskPosition` the exchange rate history when its currency differs.
- The combined series is rated like a holding, so spreading your money can lower the level.
- Holdings with no rating or under a year of history are left out and listed in `unrated`. It is
  Not rated when less than 80% of the value is covered.

The level of a holding, pie or account is free. With the risk add-on and a Trial or Pro license,
`risk_insights(found)` also gives the share of value at each level and the holdings that contribute
most to the risk. It returns `None` without them, or if the add-on fails.

| Key | Each entry has |
|---|---|
| `composition` | `level` (`None` for not rated), `value` and `share`, its percentage of the value |
| `contributors` | Up to five of `symbol`, `name`, `level`, `weight` (percentage of the value) and `contribution` (percentage of the volatility) |

## How a holding is rated

- Weekly price changes over up to five years, in the instrument's own currency, so exchange rate
  movements are not counted.
- The level comes from the yearly volatility. It goes up by one when the worst fall points two or
  more levels higher, and is then kept within the range permitted for the kind of instrument.
  Crypto, futures and leveraged or inverse funds are always level 7.
- With under a year of history you get the typical level of that kind, with `limited_data` set.
- **Not rated** (`level` is `None`) when there are no prices, or the history is short and the
  kind has no typical level.

`rating.source` says what decided the level (a `RiskSource`) and `rating.anchored` that the
permitted range moved it. `volatility` and `max_drawdown` are percentages. `beta` is only passed
through.

The volatility thresholds are those of the PRIIPs summary risk indicator: levels 2 to 7 start at
0.5%, 5%, 12%, 20%, 30% and 80% a year. PRIIPs measures a VaR-equivalent volatility and adds credit
risk, which this does not, so a level can differ from the one on a product's own document.
