# equiCast

[![CI](https://github.com/coldsofttech/equiCast/actions/workflows/ci.yml/badge.svg)](https://github.com/coldsofttech/equiCast/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/equicast)](https://pypi.org/project/equicast/)
[![Python versions](https://img.shields.io/pypi/pyversions/equicast)](https://pypi.org/project/equicast/)
[![Typed](https://img.shields.io/badge/typing-strict-blue)](https://mypy-lang.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

Market data and forecasting tools for equities, as a Python library: keep your investment
accounts, pies and holdings on your own computer, import your trades, and look up prices and
company information, all from your own code.

## What you can do

- Create user accounts with a password, and reset a forgotten one with security questions
- Keep investment accounts, the pies inside them and the holdings in each pie, in a database on
  your computer, with nothing sent to a server
- Import positions and trades from a generic CSV file or a Trading 212 export, and see which rows
  could not be used
- Search for stocks, ETFs, funds, indexes, currencies, futures and crypto by ticker or name
- Get quotes, price history, dividends, news and company profiles
- Measure growth, volatility, Sharpe ratio, maximum drawdown, price range, buy and sell pressure
  and dividend frequency from price history
- Filter, sort and search a local copy of market figures for known securities
- Get plain equiCast errors with a clear message, never a raw database or vendor exception

## Install

```sh
pip install equicast
```

Requires Python 3.11.5 or newer on 64-bit Windows, Linux or macOS, where a ready-to-use compiled
build is installed for your platform, so nothing else needs installing.

## Quick start

```python
from pathlib import Path

from equicast import EquiCast
from equicast.market import MarketSearch, Provider

ec = EquiCast(Path("equicast.db"))
ec.register("alice", "a long password")
session = ec.login("alice", "a long password")
session.accounts.create("My ISA", "ISA")

market = MarketSearch.for_provider(Provider.YAHOO_FINANCE, Path("cache"))
print(market.search("microsoft"))  # instruments matching a ticker or name
print(market.quote("MSFT"))  # the latest price, or None
```

## Packages

## Learn more

- [Python guide](packages/core/docs/guides/python.md): accounts, pies, imports, market search and
  settings
- [Changelog](packages/core/CHANGELOG.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Support](SUPPORT.md)
- [Report a problem](https://github.com/coldsofttech/equiCast/issues)

## License

Apache-2.0. See [LICENSE](LICENSE).
