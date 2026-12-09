# Development

How to work on the `equicast` package (`packages/core`). For how it is built, see
[architecture](architecture.md); for using it, see the [Python guide](guides/python.md).

Core is built on the other workspace packages. Changes to market data, metrics, screening or
broker parsing belong in [market](../../market/docs/development.md),
[metrics](../../metrics/docs/development.md), [screener](../../screener/docs/development.md) or
[integrations](../../integrations/docs/development.md), not here.

## Layout

```text
src/equicast/   the library (typed)
tests/          unit/ and integration/ tests
scripts/        wheel_smoke.py, a check for a built wheel
docs/           package documentation
pyproject.toml  package metadata and tool configuration
setup.py        compiles the package with Nuitka when PYD_BUILD=1
CHANGELOG.md    what changed in each release
```

The package is a member of the equiCast workspace, so the root `uv.lock` locks its dependencies and
the sibling packages are installed from the workspace. They are in the dev group, not in the
runtime dependencies, because the compiled wheel bundles them.

## Tooling

| Purpose | Tool |
| --- | --- |
| Environment, dependencies, build | [uv](https://docs.astral.sh/uv/) with setuptools |
| Lint and format | Ruff (line length 100) |
| Type checking | mypy (strict) |
| Tests and coverage | pytest with pytest-cov (80% minimum) |
| Database | SQLAlchemy with Alembic migrations |
| Compiled wheels | Nuitka, through cibuildwheel |

## Set up and run

```bash
uv sync --locked          # from the repository root: create .venv and install everything
cd packages/core
uv run python -c "from equicast import __version__; print(__version__)"
```

## Checks

Run from `packages/core`, and only what your change touches:

```bash
uv run pytest tests/unit --no-cov                  # unit tests
uv run pytest -m integration tests --no-cov        # end-to-end tests
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

The package's pytest settings require 80% coverage of `equicast`, so a run of a few tests fails on
coverage unless you pass `--no-cov`. Integration tests are left out of the default run.

## Tests

- **Unit tests** follow the source layout without the leading underscores:
  `_client/_pies.py` is tested under `tests/unit/client/`.
- **Integration tests** go through the public names with a temporary database. No test needs the
  network; market and import tests use made-up providers and files.
- Keep each test file to 200 lines or fewer.

## Changing the database

1. Change the table in `_db/models/`.
2. Add a numbered migration in `_db/_migrations/`. Don't edit a released one.
3. Test the migration under `tests/unit/db/`.

## Adding a public name

1. Add it to the area's folder and to that folder's `__all__`.
2. Register it in `_exports.py` and the `TYPE_CHECKING` block of `equicast/__init__.py`.
3. Update `tests/unit/test_public_api.py`, the [Python guide](guides/python.md), the package
   `README.md` and the `[Unreleased]` section of `CHANGELOG.md`.

Names re-exported from another package are added in that package first, then listed here.

## Rules to keep

- The library never prints or exits the process. Report through return values, exceptions and
  `logging`.
- Everything but the public names starts with `_`.
- Settings that can be tuned go in `_config/*.core.toml`.
- Callers get `EquiCastError` subclasses, never SQLAlchemy errors.
- Import modules inside the function or under `TYPE_CHECKING`, so `import equicast` stays cheap.
  Never use a lazy import to hide a circular import.
- No single source file may go past 300 lines (aim for 200 or fewer).

## The compiled wheel

`setup.py` with `PYD_BUILD=1` compiles `equicast` and the four packages it bundles
(`equicast_integrations`, `_market`, `_metrics` and `_screener`) from `../<package>/src`, each into
its own extension module with its stubs and the settings, templates and migrations it reads from
disk. The steps are in `build_support/`; `modules.py` lists the packages. To bundle another package,
add it there and add its third-party dependencies to `[project].dependencies`.

## Building and releasing

```bash
uv build                       # a plain-Python wheel and sdist, for a quick check
PYD_BUILD=1 uv build --wheel   # the compiled wheel (needs a C compiler)
python scripts/wheel_smoke.py  # check a built wheel (add --compiled for the compiled one)
```

The compiled wheel still ships the settings, migrations and templates as files. The release steps
are in the [repository development guide](../../../docs/development.md#releasing).
