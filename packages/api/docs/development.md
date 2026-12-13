# Development

How to work on the `equicast-api` package (`packages/api`). For how it is built, see
[architecture](architecture.md).

## Layout

```text
src/equicast_api/   the API (typed)
tests/              unit/ and integration/ tests, with a shared conftest.py
scripts/            export_openapi.py, which writes docs/openapi.json
docs/               package documentation and the generated openapi.json
pyproject.toml      package metadata and tool configuration
setup.py            compiles the package with Nuitka when PYD_BUILD=1
CHANGELOG.md        what changed in each release
```

The package is a member of the workspace in the repository root, so the root `uv.lock` locks its
dependencies.

## Tooling

| Purpose | Tool |
| --- | --- |
| Environment, dependencies, build | [uv](https://docs.astral.sh/uv/) with setuptools |
| Web framework | FastAPI, served by uvicorn |
| Lint and format | Ruff (line length 100) |
| Type checking | mypy (strict) |
| Tests and coverage | pytest with pytest-cov (80% minimum), pytest-xdist and Schemathesis |

## Set up and run

```bash
uv sync --locked                       # from the repository root
cd packages/api
uv run equicast-api      # serve on 127.0.0.1:8000
```

Copy `.env.example` to `.env` and set `EQUICAST_API_API_KEYS`, or
set `EQUICAST_API_AUTH_MODE=none` for local development only.

## Checks

Run from `packages/api`, and only what your change touches:

```bash
uv run pytest tests/unit --no-cov            # unit tests
uv run pytest -m integration tests --no-cov  # end-to-end and contract tests
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

The pytest settings require 80% coverage of `equicast_api`, so a run of a few tests fails on coverage
unless you pass `--no-cov`. Integration tests are left out of the default run.

## Tests

- **Unit tests** follow the source layout without the leading underscores and use
  `TestClient(create_app())`.
- **Integration tests** run against a real server and include the Schemathesis contract test. They
  need no network.

## Test reports

Every pytest run writes a self-contained HTML report to `test-report/api.html`, under the folder you run it from, and prints the 25 slowest tests. Sort the report by duration to find the rest. A later run, such as the integration tests, overwrites it.

CI uploads the reports of the Python 3.14 runs as `pytest-report-<package>-<unit|int>-<os>-<version>` artifacts.

## Changing the API

1. Add the route in `_routers/_v1/` and its models in `_schemas/_v1/`. Handlers stay thin and
   return a schema.
2. Regenerate the contract and commit it:
   `uv run python scripts/export_openapi.py`.
3. Add a test, and update the README and the `[Unreleased]` section of `CHANGELOG.md`.

Breaking changes go in a new `/api/v2` router.

## Rules to keep

- Logic stays in `equicast`, which never imports the API.
- Settings are read through `get_settings()`, never `os.environ`, and are documented in the README.
- Never log keys or request bodies, and never return the text of an unexpected error.
- Use `def` for handlers that may block and `async def` only when everything inside is awaited.
- Import modules inside the function or under `TYPE_CHECKING`, so importing the package stays cheap.
- No single source file may go past 300 lines (aim for about 200).

## Building and releasing

```bash
uv build                       # a plain-Python wheel and sdist, for a quick check
PYD_BUILD=1 uv build --wheel   # the compiled wheel (needs a C compiler)
```

The release steps are in the [repository development guide](../../../docs/development.md).
