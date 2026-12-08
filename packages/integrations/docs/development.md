# Development

How to work on the `equicast-integrations` package (`packages/integrations`). For how it is built,
see [architecture](architecture.md); for using it, see the [Python guide](guides/python.md).

## Layout

```text
src/equicast_integrations/  the library (typed)
tests/                      unit/ and integration/ tests, fixtures/ and a shared conftest.py
scripts/                    wheel_smoke.py, a check for a built wheel
docs/                       package documentation
pyproject.toml              package metadata and tool configuration
setup.py                    compiles the package with Nuitka when PYD_BUILD=1
CHANGELOG.md                what changed in each release
```

The package is a member of the equiCast workspace, so the root `uv.lock` locks its dependencies.

## Tooling

| Purpose | Tool |
| --- | --- |
| Environment, dependencies, build | [uv](https://docs.astral.sh/uv/) with setuptools |
| Lint and format | Ruff (line length 100) |
| Type checking | mypy (strict) |
| Tests and coverage | pytest with pytest-cov (80% minimum) and pytest-xdist |

## Set up and run

```bash
uv sync --locked          # from the repository root: create .venv and install everything
cd packages/integrations
uv run python -c "from equicast_integrations import __version__; print(__version__)"
```

## Checks

Run from `packages/integrations`, and only what your change touches:

```bash
uv run pytest tests/unit --no-cov                  # unit tests
uv run pytest -m integration tests --no-cov        # end-to-end tests
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

The package's pytest settings require 80% coverage of `equicast_integrations`, so a run of a few
tests fails on coverage unless you pass `--no-cov`. Integration tests are left out of the default
run.

## Tests

- **Unit tests** follow the source layout without the leading underscores:
  `_trading212/_parser.py` is tested in `tests/unit/trading212/test_parser.py`.
- **Integration tests** read the files in `tests/fixtures/` through the public names. No test needs
  the network.
- **Fixtures** are made up. Never commit a real export: it holds someone's trading history.

## Adding a broker

1. Add a `_<broker>/` package with a reader and its `ImportProvider`.
2. Put its column and action names in `_config/<broker>.integrations.toml`.
3. List it in `_registry.py`, including the detection order (most specific first).
4. Export the reader from `equicast_integrations/__init__.py`.
5. Add unit and integration tests, a fixture, and a sample in `tests/integration/test_edges.py`.
6. Update the [Python guide](guides/python.md), the package `README.md` and the `[Unreleased]`
   section of `CHANGELOG.md`.

## Rules to keep

- The library never prints or exits the process. Report through return values and exceptions.
- A bad row is reported, never silently dropped or guessed.
- Keep it typed: results are frozen dataclasses, and everything passes strict mypy.
- Import modules inside the function or under `TYPE_CHECKING`, so `import equicast_integrations`
  stays cheap.
- No single source file may go past 300 lines (aim for about 200).

## Building and releasing

```bash
uv build                       # a plain-Python wheel and sdist, for a quick check
PYD_BUILD=1 uv build --wheel   # the compiled wheel (needs a C compiler)
```

CI builds the compiled wheel on every pull request with `cibuildwheel` (CPython 3.15) and
smoke-tests it. The package is not published to PyPI: publishing a GitHub release only checks the
tag against the version and that the package builds. The release steps are in the
[repository development guide](../../../docs/development.md#releasing).
