# Testing

How the tests are organized, how to run them, and how CI runs them.

## Where tests live

Each package keeps its tests in `packages/<name>/tests/`:

```text
tests/unit/          fast tests, run by default; mirror the source layout
tests/integration/   slower end-to-end tests
tests/conftest.py    marks everything under an integration folder
```

The root `tests/fixtures/` holds data files shared across packages (for example the import samples). Data that only one package uses belongs with that package's tests.

Anything in an `integration` folder is marked `integration` automatically and is skipped by a normal `pytest` run. Run it with `-m integration`.

## Running

Run only what your change touches, from the repository root:

```text
uv run pytest packages/core/tests/unit/imports --no-cov     # one folder of unit tests
uv run pytest -m integration packages/core/tests/integration --no-cov
uv run pytest -n auto                                       # all unit tests, in parallel
```

The root `pyproject.toml` requires 80% coverage across all packages, so a run of a few tests fails on coverage unless you pass `--no-cov`.

## Test reports

Every pytest run writes a self-contained HTML report to `test-report/core.html`, under the folder you run it from, and prints the 25 slowest tests. Sort the report by duration to find the rest. A later run, such as the integration tests, overwrites it.

CI uploads the reports of the Python 3.14 runs as `pytest-report-<package>-<unit|int>-<os>-<version>` artifacts.

## Parallel runs

`pytest-xdist` is a development dependency. Add `-n auto` to spread tests across CPU cores; CI does this for both unit and integration tests. Tests must not depend on each other or on shared state such as fixed ports or fixed file paths, because they can run in any order and in different processes. Use pytest's `tmp_path` for files.

## Writing tests

- Put a test in `unit/` unless it needs the real network, real processes or a built wheel; those go in `integration/`.
- Keep every test file at 200 lines or fewer; split by topic instead of growing a file.
- Test the public API. Internals are private, so reach them only through the public classes where possible.
- Add a test for every bug fix and every new behavior; coverage must stay at or above 80%.

## CI

[ci.yml](../../../.github/workflows/ci.yml) runs the unit and integration tests once per package through the shared [run-pytest action](../../../.github/actions/run-pytest/action.yml), on every supported Python version on Linux and on the oldest one on Windows and macOS. See [Development](development.md#ci) for the full pipeline.
