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
- **Market search**: find instruments by ticker or name, and get quotes, price history, dividends,
  news, company profiles, key figures and growth and risk measures through any market data vendor.
- **Settings and logs**: per-user settings, and problems written to log files with a level you can
  choose.
- **Plain errors**: a problem is reported as an equiCast error, such as `ValidationError` or
  `InvalidCredentialsError`, never as a raw database or vendor exception.

## Install

```bash
pip install equicast
```

The wheels are compiled for Windows, Linux and macOS and already include the market, metrics,
screener and integrations packages, so nothing else needs installing. To work on the code, run
`uv sync` from the repository root.

It needs Python 3.11.5 or newer.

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

Limits, choices and cache times, such as how long a picture or a name may be, are read from the
TOML files in `config/`.

## Build your own front end

Everything a user interface or command line needs is public in `equicast`, grouped by feature
(`equicast.users`, `equicast.pies`, `equicast.imports`, `equicast.market`, `equicast.screener` and
more), including what it needs from the market, screener, metrics and integrations packages. You
never need to import anything that starts with an underscore.

## More

- [Python guide](docs/guides/python.md)
- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
