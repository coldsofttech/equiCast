# Pies

A pie is a named slice of an account with target weights.

```python
pie = session.pies.add(isa.id, "Tech", description="Big tech")

# Replace what the pie holds with (symbol, percent) pairs.
session.pies.replace_holdings(isa.id, pie.id, [("MSFT", 60), ("AAPL", 40)], price_of=price_of)
```

`price_of` is an optional `Callable[[str], float | None]` that returns a symbol's price in the
user's currency. Without it, a `PieHolding`'s `price`, `value`, `actual_pct` and `drift_pct` stay
`None`.

| Method | Returns |
|---|---|
| `add(account_id, name, description="", icon=None)` | `Pie` |
| `list(account_id)` | `list[Pie]` |
| `get(account_id, pie_id)` | `Pie` |
| `update(account_id, pie_id, name, description="", icon=None)` | `Pie` |
| `delete(account_id, pie_id)` | `None` |
| `holdings(account_id, pie_id, price_of=None)` | `list[PieHolding]` |
| `replace_holdings(account_id, pie_id, allocations, price_of=None)` | `list[PieHolding]` |
| `import_holding(account_id, pie_id, symbol, percent, price_of=None)` | `list[PieHolding]`: move part of an account holding into the pie |
| `export_holding(account_id, pie_id, symbol, percent, price_of=None)` | `list[PieHolding]`: move part of a pie holding back |

Limits: name 100, description 500, icon 100 characters.

## Errors

| Error | When |
|---|---|
| `PieExistsError` | The account already has a pie with this name |
| `UnknownPieError` | The account has no pie with this id |
| `UnknownHoldingError` | The holding to move is not in the account or the pie |
| `PieHoldingInUseError` | A holding that still has a quantity would be removed from its pie |
| `PieNotEmptyError` | A pie that still holds a quantity would be deleted |
| `UnknownAccountError`, `ValidationError` | As elsewhere |

## PieHistory

```python
from equicast.pies import PieHistory

history = PieHistory(Path("equicast.db"))
history.steps(user_id, isa.id, pie.id)  # {symbol: [Step, ...]}, oldest first
history.realised(user_id, isa.id, pie.id)  # realised profit
```

The helpers for value over time and allocation (`build_value_series`, `day_change`,
`realised_profit`, `by_sector`, `by_group`, `weighted_rates`, `asset_class`, `cap_band`) are in
[Valuation and allocation](valuation.md).
