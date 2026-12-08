# Development

How to work on the `equicast-screener` package (`packages/screener`). For how it is built, see
[architecture](architecture.md); for using it, see the [Python guide](guides/python.md).

## Layout

```text
src/equicast_screener/  the library (typed)
tests/                  unit/ and integration/ tests, with a shared conftest.py
scripts/                wheel_smoke.py, a check for a built wheel
tools/                  listing.py, which rebuilds the shipped listings
docs/                   package documentation
pyproject.toml          package metadata and tool configuration
setup.py                compiles the package with Nuitka when PYD_BUILD=1
CHANGELOG.md            what changed in each release
```

The package is a member of the equiCast workspace, so the root `uv.lock` locks its dependencies.

## Tooling

| Purpose | Tool |
| --- | --- |
| Environment, dependencies, build | [uv](https://docs.astral.sh/uv/) with setuptools |
| Lint and format | Ruff (line length 100) |
| Type checking | mypy (strict) |
| Tests and coverage | pytest with pytest-cov (80% minimum) and pytest-xdist |
| Database | SQLAlchemy with Alembic migrations |

## Set up and run

```bash
uv sync --locked          # from the repository root: create .venv and install everything
cd packages/screener
uv run python -c "from equicast_screener import __version__; print(__version__)"
```

## Checks

Run from `packages/screener`, and only what your change touches:

```bash
uv run pytest tests/unit --no-cov                  # unit tests
uv run pytest -m integration tests --no-cov        # end-to-end tests
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

The package's pytest settings require 80% coverage of `equicast_screener`, so a run of a few tests
fails on coverage unless you pass `--no-cov`. Integration tests are left out of the default run.

## Tests

- **Unit tests** follow the source layout without the leading underscores:
  `_store/_write/_primary.py` is tested in `tests/unit/store/write/test_primary.py`.
- **Integration tests** go through the public names with a made-up vendor and a temporary database.
  Everything in an `integration` folder is marked automatically. No test needs the network.

## Changing the database

1. Change the table in `_db/_models/`.
2. Add a numbered migration in `_db/_migrations/versions/`. Don't edit a released one.
3. Test the migration under `tests/unit/db/migrations/`.

## Updating the shipped listings

```bash
uv run python packages/screener/tools/listing.py   # from the repository root
```

It needs the network and takes several minutes. `--region` and `--type` limit what is rebuilt, and
`--help` lists the choices. The files under `_listings/` are generated, so don't edit them by hand.

## Rules to keep

- The library never prints or exits the process. Report through return values, exceptions and
  `logging`.
- Settings that can be tuned go in `_config/sync.screener.toml`.
- Callers get `ScreenerError` subclasses, never SQLAlchemy errors.
- Import modules inside the function or under `TYPE_CHECKING`, so `import equicast_screener` stays
  cheap.
- No single source file may go past 300 lines (aim for about 200).
- Update the [Python guide](guides/python.md), the package `README.md` and the `[Unreleased]`
  section of `CHANGELOG.md` when public behaviour changes.

## Building and releasing

```bash
uv build                       # a plain-Python wheel and sdist, for a quick check
PYD_BUILD=1 uv build --wheel   # the compiled wheel (needs a C compiler)
```

The compiled wheel still ships the settings, listings and migrations as files. The release steps
are in the [repository development guide](../../../docs/development.md#releasing).
