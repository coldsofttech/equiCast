# Accounts and holdings

## session.accounts

```python
isa = session.accounts.create("My ISA", "ISA", description="Long term", vendor="Trading 212")
for account in session.accounts.list():
    print(account.id, account.name, account.account_type)
session.accounts.update(isa.id, "Stocks ISA", "ISA")
session.accounts.delete(isa.id)  # and everything in it
```

| Method | Returns |
|---|---|
| `create(name, account_type, description="", vendor="", icon=None)` | `Account` |
| `list()` | `list[Account]` |
| `get(account_id)` | `Account` |
| `update(account_id, name, account_type, description="", vendor="", icon=None)` | `Account` |
| `delete(account_id)` | `None` |

`account_type` is one of `ISA`, `GIA`, `SIPP`, `LISA`, `JISA`. Limits: name 100, description 500,
vendor 100, icon 100 characters. Errors: `ValidationError`, `AccountExistsError` (same name),
`UnknownAccountError`.

## session.holdings

```python
holding = session.holdings.add(
    isa.id,
    "MSFT",
    name="Microsoft",
    exchange="NMS",
    instrument_type="EQUITY",
    quantity=3,
    average_price=410.0,
)
session.holdings.list(isa.id)
session.holdings.bought(isa.id)  # {"MSFT": (3.0, 1230.0, "USD")}: quantity, amount, currency
session.holdings.remove(isa.id, "MSFT")
```

| Method | Returns |
|---|---|
| `add(account_id, ticker, name="", exchange="", instrument_type="", website="", quantity=0.0, average_price=0.0)` | `Holding` |
| `list(account_id)` | `list[Holding]` |
| `bought(account_id)` | `dict[str, tuple[float, float, str]]` |
| `remove(account_id, ticker)` | `None` |

Tickers are at most 20 characters, other text 253. Errors: `ValidationError`,
`HoldingExistsError`, `UnknownAccountError`.

## AccountHistory

Replays an account's trades, direct and in its pies, into what it held after each trade.

```python
from equicast.accounts import AccountHistory

history = AccountHistory(Path("equicast.db"))
steps = history.steps(session.user.id, isa.id)  # {"MSFT": [Step(date, shares, cost), ...]}
history.realised(session.user.id, isa.id)  # profit already taken, in the default currency
```

`Step` is described in [Valuation and allocation](valuation.md#value-over-time).
