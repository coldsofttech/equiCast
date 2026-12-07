# Development

How to work on the `equicast-market` package (`packages/market`). For how it is built, see
[architecture](architecture.md); for using it, see the [Python guide](guides/python.md).

## Layout

```text
src/equicast_market/   the library: all the logic, never exits the process (typed)
tests/                 unit/ and integration/ tests, with a shared conftest.py
scripts/               wheel_smoke.py, a check for a built wheel
docs/                  package documentation
pyproject.toml         package metadata and tool configuration
setup.py               compiles the package with Nuitka when PYD_BUILD=1
CHANGELOG.md           what changed in each release
```

The package is a member of the equiCast workspace, so the root `uv.lock` locks its dependencies.

## Tooling

| Purpose | Tool |
| --- | --- |
| Environment, dependencies, build | [uv](https://docs.astral.sh/uv/) with setuptools |
| Lint and format | Ruff (line length 100) |
| Type checking | mypy (strict) |
| Tests and coverage | pytest with pytest-cov (80% minimum) and pytest-xdist |

Python 3.11 is the oldest supported version (the repository's `.python-version`), so don't use newer syntax. The
package supports 3.11.5 to 3.15.

## Set up and run

```bash
uv sync --locked          # from the repository root: create .venv and install everything
cd packages/market
uv run python -c "from equicast_market import __version__; print(__version__)"
```

The `dev` dependency group installs both extras (`cache` and `yfinance`), so every test can run.

## Checks

Run from `packages/market`, and only what your change touches:

```bash
uv run pytest tests/unit --no-cov                  # unit tests
uv run pytest -m integration tests --no-cov        # slower end-to-end tests
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

The package's pytest settings require 80% coverage of `equicast_market`, so a run of a few tests
fails on coverage unless you pass `--no-cov`. Integration tests are marked `integration` and are
left out of the default run. mypy runs in strict mode over `src` and `tests`.

## Tests

```text
tests/
  conftest.py     shared fixtures
  unit/           folders that mirror the source layout
  integration/    slower end-to-end tests
```

- **Unit tests** follow the source layout: a change in `providers/yfinance` is tested under
  `tests/unit`.
- **Don't call the real vendor in unit tests.** Use fakes so tests are fast and don't depend on
  Yahoo being up or on the network.
- **Marker.** Anything slower or that needs the real vendor or an installed wheel belongs in
  `integration/` and carries the `integration` marker.

### Smoke test a built wheel

`scripts/wheel_smoke.py` checks that a built wheel imports and works. `cibuildwheel` runs it against
the compiled wheel (`--compiled`). It is separate from the pytest suites.

## Changing the package

1. Put the logic in the module that owns it (see the module map in [architecture](architecture.md)).
   A new vendor lookup gets its own small module under `providers/yfinance/`.
2. Name everything internal with a leading underscore, modules included. A new public name has none
   and goes in its package's `__all__` (usually `equicast_market/__init__.py`), with its entry in the
   lazy loader there. Add it to the public surface in [architecture](architecture.md).
3. Add unit tests, and an integration test when the change touches the vendor.
4. If you change public behavior, update the guide in `docs/guides/python/`, the package
   `README.md` and the `[Unreleased]` section of `CHANGELOG.md`. Keep changelog entries to a line
   or two, from a reader's point of view.

## Rules to keep

- The library never prints or exits the process. Report through return values, exceptions and
  `logging`. Ruff rejects `print` (scripts are the exception).
- Every vendor failure becomes a `MarketDataError` (or `RateLimitError`). A vendor exception must
  never reach the caller.
- A missing figure is `None`, never zero.
- Keep it typed: models are frozen, and everything passes strict mypy.
- Import heavy modules inside the function or under `TYPE_CHECKING`, so `import equicast_market`
  stays cheap.
- The package has no runtime dependencies. Vendors and the cache are optional extras; adding a
  dependency needs a strong reason.
- No single source file may go past 300 lines (aim for about 200). Split it instead.
- Explain any `# noqa` with a reason in the comment.

## Building and releasing

```bash
uv build                   # a plain-Python wheel and sdist, for a quick check
PYD_BUILD=1 uv build --wheel   # the compiled wheel (needs a C compiler)
```

CI builds the compiled wheel on every pull request with `cibuildwheel` (CPython 3.15), which compiles
the package with Nuitka and smoke-tests the result. The package is not published to PyPI: publishing a
GitHub release only checks the tag against the version and that the package builds. Without `PYD_BUILD`, `uv sync`, tests and coverage run
against the plain sources.

The version is `__version__` in `src/equicast_market/__init__.py`, and setuptools reads it at build
time. Don't change it or publish unless you are the maintainer cutting a release; bump it and update
`CHANGELOG.md` together.
