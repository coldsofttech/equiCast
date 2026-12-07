# equiCast

[![CI](https://github.com/coldsofttech/equiCast/actions/workflows/ci.yml/badge.svg)](https://github.com/coldsofttech/equiCast/actions/workflows/ci.yml)
[![Typed](https://img.shields.io/badge/typing-strict-blue)](https://mypy-lang.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![License](https://img.shields.io/github/license/coldsofttech/equiCast)](LICENSE)

Market data and forecasting tools for equities. The first package, [equicast-market](packages/market/README.md), provides quotes, price history, dividends, news and company profiles.

## Installation

Requires Python 3.11.5 or newer.

```bash
pip install "equicast-market[yfinance,cache] @ git+https://github.com/coldsofttech/equiCast.git#subdirectory=packages/market"
```

## Learn more

- [Python guide](packages/market/docs/guides/python.md): getting market data from your code.
- [Changelog](packages/market/CHANGELOG.md): what changed in the market package.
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
