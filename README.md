# equiCast

[![CI](https://github.com/coldsofttech/equiCast/actions/workflows/ci.yml/badge.svg)](https://github.com/coldsofttech/equiCast/actions/workflows/ci.yml)
[![Typed](https://img.shields.io/badge/typing-strict-blue)](https://mypy-lang.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![License](https://img.shields.io/github/license/coldsofttech/equiCast)](LICENSE)

Market data and forecasting tools for equities.

| Package | What it gives you |
| --- | --- |
| [equicast](packages/core/README.md) | Accounts, pies, holdings, transaction imports and market search, stored on your computer. |
| [equicast-integrations](packages/integrations/README.md) | Read positions and trades from a generic CSV or a Trading 212 export. |
| [equicast-market](packages/market/README.md) | Quotes, price history, dividends, news and company profiles. |
| [equicast-metrics](packages/metrics/README.md) | Compound annual growth, volatility, Sharpe ratio, maximum drawdown, price range, buy and sell pressure and dividend frequency. |
| [equicast-screener](packages/screener/README.md) | A local copy of market figures for known securities that you can filter, sort and search. |

## Installation

Requires Python 3.11.5 or newer.

Everything in one install (compiled wheels for Windows, Linux and macOS, with the market, metrics, screener and integrations packages built in):

```bash
pip install equicast
```

Or install a single package from this repository.

Market data:

```bash
pip install "equicast-market[yfinance,cache] @ git+https://github.com/coldsofttech/equiCast.git#subdirectory=packages/market"
```

Metrics (install market data first):

```bash
pip install "equicast-metrics @ git+https://github.com/coldsofttech/equiCast.git#subdirectory=packages/metrics"
```

Integrations:

```bash
pip install "equicast-integrations @ git+https://github.com/coldsofttech/equiCast.git#subdirectory=packages/integrations"
```

Screener (from a clone of this repository):

```bash
uv sync
```

## Learn more

- Core: [Python guide](packages/core/docs/guides/python.md) and [changelog](packages/core/CHANGELOG.md).
- Integrations: [Python guide](packages/integrations/docs/guides/python.md) and [changelog](packages/integrations/CHANGELOG.md).
- Market data: [Python guide](packages/market/docs/guides/python.md) and [changelog](packages/market/CHANGELOG.md).
- Metrics: [Python guide](packages/metrics/docs/guides/python.md) and [changelog](packages/metrics/CHANGELOG.md).
- Screener: [guide](packages/screener/README.md) and [changelog](packages/screener/CHANGELOG.md).
- [Support](SUPPORT.md): where to get help.

## Development

```bash
git clone https://github.com/coldsofttech/equiCast.git
cd equiCast
uv sync
uv run pre-commit install --hook-type pre-commit --hook-type post-commit
uv run pytest
```

See the [development guide](docs/development.md) for linting, type checking and releasing.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please report security issues privately as described in [SECURITY.md](SECURITY.md).

## License

Released under the [Apache License 2.0](LICENSE).
