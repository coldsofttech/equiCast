# Python guide

Everything a user interface or command line needs is public in the `equicast` package, so you can
build your own on it without reaching into anything that starts with an underscore. The other
equiCast packages ([market](python/market-providers.md),
[screener](python/screener.md)) are used through it too.

Nothing here prints or exits. A problem is raised as an error from `equicast.errors`.

```python
from pathlib import Path

from equicast import EquiCast

ec = EquiCast(Path("equicast.db"))
ec.register("alice", "a long password")
session = ec.login("alice", "a long password")

isa = session.accounts.create("My ISA", "ISA")
session.holdings.add(isa.id, "MSFT", quantity=3, average_price=410.0)
session.transactions.add(isa.id, "MSFT", "2024-03-01", "BUY", 3, 410.0)
```

## Contents

| Page | What it covers |
|---|---|
| [Sessions and users](python/session.md) | `EquiCast`, `Session`, registering, logging in, recovery, the profile and settings |
| [Accounts and holdings](python/accounts.md) | `session.accounts`, `session.holdings` and `AccountHistory` |
| [Pies](python/pies.md) | `session.pies`, allocations, drift and `PieHistory` |
| [Risk levels](python/risk.md) | `equicast.risk`: the seven levels and the limits for each kind of instrument |
| [Transactions](python/transactions.md) | `session.transactions`, pages, sides and sorting |
| [Goals](python/goals.md) | `session.goals`, what funds a goal, progress and status |
| [Watchlists](python/watchlists.md) | `session.watchlists`, items, built-in lists and quotes |
| [Importing files](python/imports.md) | `session.imports`, previews, remapping, committing and past runs |
| [Valuation and allocation](python/valuation.md) | `Valuer`, `Valuation`, weights, classes, growth blending and value over time |
| [Market data, ISINs and community lists](python/market.md) | `MarketSearch`, `Workspace`, `IsinStore`, `TickerMapper`, the community lists and the re-exported packages |
| [Add-ons and licensing](python/licensing.md) | Loading Pro add-ons, licenses and Pro diversification and risk insights |
| [Choices](python/choices.md) | Every list and limit a form offers, with its values |
| [Models](python/models.md) | Every data type and its fields |
| [Errors and logging](python/errors.md) | The error tree, how to handle it, and `setup_logging` |

## Where to import from

| Import from | What it holds |
|---|---|
| `equicast` | `EquiCast`, `Session`, the errors, `__version__`, `default_db_path`, logging setup and the commonest names below |
| `equicast.users` | `MIN_PASSWORD_LENGTH` and `QUESTION_SETS` |
| `equicast.accounts` | `AccountHistory` |
| `equicast.pies` | `PieHistory`, value-over-time and allocation helpers |
| `equicast.holdings` | `Valuer`, `Valuation`, `total_of` |
| `equicast.imports` | Preview and result types, limits and the broker file readers |
| `equicast.workspace` | `Workspace`, a user's cache folder holding the Screener store and market search |
| `equicast.market` | `MarketSearch`, `Provider`, quotes, history, news, events, ISINs and ticker mapping |
| `equicast.screener` | The Screener store, sync, filters, rows, scope, and the types and sort fields a filter accepts |
| `equicast.metrics` | Growth and risk measures: [guide](python/metrics.md) |
| `equicast.community` | Community lists and the links for reporting a missing ticker or ISIN |
| `equicast.choices` | The lists a form offers: currencies, account types, tax bands, periods and more |
| `equicast.models` | Every data type the stores and the other packages return |
| `equicast.errors` | Every error, including the ones the other packages raise |

Names load when first used, so importing a package is cheap.

## Installation

`equicast` needs Python 3.14 or newer. Inside the equiCast workspace, `uv sync` from the
repository root installs it. The package is not published to PyPI.
