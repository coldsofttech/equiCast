# equiCast

[![CI](https://github.com/coldsofttech/equiCast/actions/workflows/ci.yml/badge.svg)](https://github.com/coldsofttech/equiCast/actions/workflows/ci.yml)
[![Security](https://github.com/coldsofttech/equiCast/actions/workflows/security.yml/badge.svg)](https://github.com/coldsofttech/equiCast/actions/workflows/security.yml)
[![PyPI](https://img.shields.io/pypi/v/equicast)](https://pypi.org/project/equicast/)
[![Python](https://img.shields.io/badge/python-3.14%2B-blue)](https://www.python.org/downloads/)
[![Library platforms](https://img.shields.io/badge/library-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)](#equicast-for-python)
[![Desktop platform](https://img.shields.io/badge/desktop-Windows-0078D6)](#equicast-desktop)
[![Typed](https://img.shields.io/badge/typing-strict-blue)](https://mypy-lang.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

Track and analyse your investments on your own computer: keep accounts, pies and holdings, import
your trades, and look up prices and company information. Your data stays with you.

equiCast comes in two editions:

| Edition | For | Runs on |
| --- | --- | --- |
| [equiCast for Python](#equicast-for-python) | Using it from your own code | Windows, Linux, macOS |
| [equiCast Desktop](#equicast-desktop) | Using it as an app, with no code | Windows only |

## What you can do

- Create user accounts with a password, and reset a forgotten one with security questions
- Keep investment accounts, pies and holdings, with target allocations and your trades,
  and move a trade between an account and its pies
- Enter trade prices as the market quotes them, such as pence for London shares, and see costs
  and profit or loss in your currency
- Import positions and trades from a CSV file or a Trading 212 export, and review the problems
  before anything is saved. Long lists are shown a page at a time. You see how far a large import
  has got and how long is left, and can cancel it
- Try the desktop app with `--demo`: it starts empty and deletes what you did when you close it
- Search for stocks, ETFs, funds, indexes, currencies, futures and crypto, and get quotes, price
  history, dividends, news and company profiles
- See which sectors an account or pie is really in, looking inside funds, with bonds, cash and
  anything unclassified shown separately, with a Well spread, Moderate or Concentrated label
  (guidance only; Pro adds the concentration measures, the holdings behind each sector and
  the industry breakdown), and the date fund data was fetched
- See what an ETF or mutual fund holds: its largest holdings, sectors and asset allocation
- See a risk level from 1 to 7 for each holding, pie and account through the API, from past price
  movements (guidance only; Pro adds the levels by composition and the biggest contributors)
- Open the risk chip in a holding's header to see its level, figures and why it has that level
- See the risk of a pie or account in its header: one level, or the value by level (Pro), chosen in
  Settings
- Measure growth and risk, and see what your holdings are worth in your currency
- Open your accounts quickly: prices, history and company details of what you hold or watch are
  kept up to date in the background and shared by everyone on the computer, so pages show stored
  values straight away, with the last update visible in the desktop app's settings
- Screen a local copy of market figures for known securities

## Pro

equiCast is free to use. Pro add-ons give deeper diversification and risk insights, more heatmap
options, comparison against market indexes and the Ex-dividend soon watchlist, and a Trial or Pro license for your computer unlocks them.

### Compare plans

| Feature | Free | Trial | Pro |
| --- | :---: | :---: | :---: |
| Accounts, pies and holdings | ✅ | ✅ | ✅ |
| Compare holdings, pies, accounts and indexes like for like | ✅ | ✅ | ✅ |
| Compare a holding, pie or account against an index | — | ✅ | ✅ |
| Watchlists, Screener and goals | ✅ | ✅ | ✅ |
| Ex-dividend soon built-in watchlist | — | ✅ | ✅ |
| Sector, asset and market cap allocation | ✅ | ✅ | ✅ |
| Sector concentration label and group count | ✅ | ✅ | ✅ |
| Risk level of a holding, pie and account | ✅ | ✅ | ✅ |
| Risk composition by level and contributors | — | ✅ | ✅ |
| Holdings behind each sector | — | ✅ | ✅ |
| Concentration measures: largest, effective number and top 3 | — | ✅ | ✅ |
| Industry allocation | — | ✅ | ✅ |
| Holdings heatmap of your 30 largest holdings, with balanced tile sizes | ✅ | ✅ | ✅ |
| Heatmap colour modes, period returns, grouping, expanding Other and image export | — | ✅ | ✅ |
| **Valid for** | No expiry | 14 days | 1 year |

In the desktop app, the same table is under **App settings**, **License**: select **Show more**
under the Trial or Pro choice.

### Get a license

You need the Pro add-ons to activate a license. You can request one before installing them.

1. Open **App settings** from the dock and go to **License**.
2. Choose **Trial** or **Pro**, select **Generate device ID** and email it to the address shown.
3. Select **Choose license file** and pick the `.eclic` file you get back, or paste its key.

A key works only on the computer it was issued for. Locked Pro features unlock once the key is
active, and lock again if it expires or you remove it.

Using the Python package? See
[Add-ons and licensing](packages/core/docs/guides/python/licensing.md).

## equiCast for Python

```sh
pip install equicast
```

Needs Python 3.14 or newer on 64-bit Windows, Linux or macOS. The compiled build for your platform
includes everything.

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

### Guides

- [Python guide](packages/core/docs/guides/python.md): start here
- [Accounts](packages/core/docs/guides/python/accounts.md), [pies](packages/core/docs/guides/python/pies.md), [transactions](packages/core/docs/guides/python/transactions.md) and
  [valuation](packages/core/docs/guides/python/valuation.md)
- [Imports](packages/core/docs/guides/python/imports.md) and [broker files](packages/core/docs/guides/python/integrations.md)
- [Market data](packages/core/docs/guides/python/market.md), [Screener](packages/core/docs/guides/python/screener.md) and [growth and risk](packages/core/docs/guides/python/metrics.md)
- [Errors](packages/core/docs/guides/python/errors.md)

## equiCast Desktop

The same features in a native Windows window: a dashboard, account and pie pages with charts,
a page for each instrument, imports and the Screener. There is no server to set up.

It comes as a Windows setup and a portable zip, for 64-bit Windows, attached to GitHub releases. It
is not on PyPI. You can also run or build it from source.

- [Desktop app](packages/desktop/README.md): features, installing and running from source
- [Desktop guide](packages/desktop/docs/guide/README.md): coming soon
- [Desktop installer](packages/desktop/docs/installer.md): building the setup yourself

## Add-ons

Licensed add-ons are built against `equicast-addon-api`, attached to each release. See the
[Add-on API](packages/addon-api/docs/architecture.md).

## Learn more

- [Documentation](docs/README.md): how the project is built, tested and released
- Changelogs: [project](CHANGELOG.md), [library](packages/core/CHANGELOG.md),
  [desktop](packages/desktop/CHANGELOG.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Support](SUPPORT.md)
- [Report a problem](https://github.com/coldsofttech/equiCast/issues)

## License

Apache-2.0. See [LICENSE](LICENSE). The desktop app also asks you to accept its
[terms of use](https://coldsofttech.github.io/equiCast/terms.html). See the
[privacy statement](https://coldsofttech.github.io/equiCast/privacy.html) for what stays on your
computer.
