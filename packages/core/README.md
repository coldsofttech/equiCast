# equicast

The core of equiCast: everything the app does with your accounts and your market data, in one
library with no printing and no exiting, so the desktop app, the HTTP API and the command line can
all reuse it.

## What it does

- **User accounts**: sign up, sign in, change a password and keep a profile picture. Security
  questions let someone reset a forgotten password, and repeated wrong answers lock the reset for a
  few minutes.
- **Investment accounts, pies and holdings**: keep each user's accounts, the pies inside them and
  the holdings in each pie, in a local SQLite database created on first use.
- **Watchlists**: follow instruments without holding them, in as many lists as you like, with a
  note on each and up to five lists pinned.
- **Goals**: set a target, fund it with shares of your accounts and pies, and see how far it
  has got.
- **Market search**: find instruments by ticker or name, and get quotes, price history, dividends,
  news, company profiles and key figures through any market data vendor, with downloaded data
  cached so repeat lookups are fast.
- **Screener**: keep a local copy of figures for every known security, then screen and search it by
  your own filters.
- **Imports**: read trades and average-price files from CSV and Trading 212 exports into your
  pies, with a preview before anything is saved.
- **Growth and risk**: measure how a holding, pie or account has grown and how risky it has been.
- **Settings and logs**: per-user settings, and problems written to log files with a level you can
  choose.
- **Plain errors**: a problem is reported as an equiCast error, such as `ValidationError` or
  `InvalidCredentialsError`, never as a raw database or vendor exception.

## Install

```bash
pip install equicast
```

The wheels are compiled for Windows, Linux and macOS and already include everything,
so nothing else needs installing. To work on the code, run
`uv sync` from the repository root.

It needs Python 3.14 or newer.

## Use it

```python
from pathlib import Path

from equicast import EquiCast
from equicast.market import MarketSearch, Provider

ec = EquiCast(Path("equicast.db"))
ec.register("alice", "a long password")
session = ec.login("alice", "a long password")
session.accounts.create("My ISA", "ISA")

market = MarketSearch.for_provider(Provider.YAHOO_FINANCE, Path("cache"))
market.search("microsoft")  # instruments matching a ticker or name
market.quote("MSFT")  # the latest price, or None
```

To keep one user's downloaded data together, use `Workspace`. It decides where the Screener's data
and the market cache go, and hands back both ready to use. `Workspace.shared()` is for what
belongs to no user, and `delete()` removes a workspace's files:

```python
from equicast import Workspace

workspace = Workspace.for_user(session.profile.guid())  # or Workspace(Path("folder"))
workspace.screener_store()  # the Screener's data
workspace.market_search(Provider.YAHOO_FINANCE)  # a market search that uses it
```

Limits, choices and cache times, such as how long a picture or a name may be, are built in to the package
as settings files.

## Build your own front end

Everything a user interface or command line needs is public in `equicast`, grouped by feature
(`equicast.users`, `equicast.pies`, `equicast.imports`, `equicast.integrations`,
`equicast.market`, `equicast.screener`, `equicast.metrics`, `equicast.risk` and more). You never need to import
anything that starts with an underscore.

## More

- [Python guide](docs/guides/python.md)
- [Architecture](docs/architecture.md)
- [Integrations](docs/integrations.md)
- [Community lists](docs/community.md)
- [Screener](docs/screener.md)
- [Risk levels](docs/guides/python/risk.md)
- [Development](docs/development.md)
- [Testing](docs/testing.md)
- [Security](docs/security.md)
- [Packaging](docs/packaging.md)
- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
