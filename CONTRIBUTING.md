# Contributing

Thanks for taking the time to contribute! By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Reporting bugs and requesting features

Open an issue using one of the provided forms. Search existing issues first. For security problems, do **not** open an issue; follow [SECURITY.md](SECURITY.md).

## Repository layout

One uv workspace holds the packages under `packages/`, each with its own `src/`, `tests/`, `docs/` and `CHANGELOG.md`:

| Package | What it is |
| --- | --- |
| `core` | The `equicast` library. Its release wheel also bundles the four packages below |
| `integrations` | The `equicast-integrations` library: CSV and Trading 212 imports |
| `market` | The `equicast-market` library: market data from Yahoo Finance |
| `metrics` | The `equicast-metrics` library: calculations from price history |
| `screener` | The `equicast-screener` library: a local, searchable copy of market figures |

Repository docs are in `docs/`, and the changelog is the root `CHANGELOG.md`.

## Submitting changes

1. Fork the repository and create a branch from `main`.
2. Make your change, keeping it focused on one thing.
3. Set up with [uv](https://docs.astral.sh/uv/): `uv sync`, then `uv run pre-commit install --hook-type pre-commit --hook-type post-commit`.
4. Run the checks for what you changed (below) before you push.
5. Add an entry under `[Unreleased]` in `CHANGELOG.md` (one or two lines, written from a reader's point of view). Changes to a package go in that package's `packages/<name>/CHANGELOG.md` too.
6. Open a pull request and fill in the template.

## Checks by area

Run these from the repository root, only for what you changed.

| You changed | Run |
| --- | --- |
| The core package (`packages/core`) | `uv run ruff check packages/core`, `uv run ruff format --check packages/core`, `uv run mypy packages/core/src` and `uv run pytest packages/core/tests`; see its [development guide](packages/core/docs/development.md) |
| The integrations package (`packages/integrations`) | `uv run ruff check packages/integrations`, `uv run ruff format --check packages/integrations`, `uv run mypy packages/integrations/src` and `uv run pytest packages/integrations/tests`; see its [development guide](packages/integrations/docs/development.md) |
| The market package (`packages/market`) | `uv run ruff check packages/market`, `uv run ruff format --check packages/market`, `uv run mypy packages/market/src` and `uv run pytest packages/market/tests`; see its [development guide](packages/market/docs/development.md) |
| The metrics package (`packages/metrics`) | `uv run ruff check packages/metrics`, `uv run ruff format --check packages/metrics`, `uv run mypy packages/metrics/src` and `uv run pytest packages/metrics/tests`; see its [development guide](packages/metrics/docs/development.md) |
| The screener package (`packages/screener`) | `uv run ruff check packages/screener`, `uv run ruff format --check packages/screener`, `uv run mypy packages/screener/src` and `uv run pytest packages/screener/tests`; see its [development guide](packages/screener/docs/development.md) |
| Docs or the repository files | `uv run pre-commit run --files <files>` |

See [development](docs/development.md) and [testing](docs/testing.md) for the details.

## Pull request rules

- `main` is protected: changes land through pull requests that are squash-merged.
- Required checks must pass and the branch must be up to date.
- A code owner must review, and all conversations must be resolved.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/), for example `fix: handle empty input`.
