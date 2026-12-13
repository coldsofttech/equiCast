# Transactions

```python
trade_id = session.transactions.add(isa.id, "MSFT", "2024-03-01", "BUY", 3, 410.0)
session.transactions.update(isa.id, "MSFT", trade_id, "2024-03-01", "BUY", 4, 410.0)
session.transactions.delete(isa.id, "MSFT", trade_id)

page = session.transactions.for_holding(
    isa.id, "MSFT", page=1, size=10, side="SELL", sort="date", ascending=False
)
print(page.total)
for trade in page.items:
    print(trade.trade_date, trade.side, trade.quantity, trade.price, trade.realised)
```

| Method | Returns |
|---|---|
| `add(account_id, ticker, trade_date, side, quantity, price, fx_rate=None, pie_id=0, currency=None)` | `int`, the new id |
| `update(account_id, ticker, trade_id, trade_date, side, quantity, price, fx_rate=None, currency=None, pie_id=None)` | `None` |

`price` is in the currency the listing quotes: pass `currency="GBp"` for a price in pence. Without
it, the holding's stored currency is used.

`pie_id` on `update` moves the trade to that pie, or to the account when 0.
| `delete(account_id, ticker, trade_id)` | `None` |
| `for_holding(account_id, ticker, page=1, size=5, side=None, sort="date", ascending=False)` | `TransactionPage` |
| `for_scope(account_id, pie_id=None, page=1, size=5, side=None, sort="date", ascending=False)` | `TransactionPage`: a pie's trades, or the account's and its pies' |

## Values

| Argument | Accepts |
|---|---|
| `trade_date` | `YYYY-MM-DD`, today or earlier |
| `side` | `"BUY"` or `"SELL"` (case-insensitive when writing); also the filter for `side=` |
| `quantity`, `price`, `fx_rate` | Above zero (`fx_rate` may be `None`) |
| `pie_id` | `0` for the account itself, or a pie's id |
| `sort` | `date`, `side`, `quantity`, `price`, `fx_rate`, `cost_price`, `total_value`, `balance` |
| `size` | 1 to 100; larger or smaller is clamped. `page` below 1 is treated as 1 |

Errors: `ValidationError` for a bad value, `UnknownAccountError`, `NotFoundError` for a missing
pie or trade. See `Transaction` and `TransactionPage` in [Models](models.md).
