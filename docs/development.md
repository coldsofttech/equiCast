# Development

## Layout

The repository is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/): one lock file and virtual environment for every package.

```text
packages/market/   the equicast-market package (src, tests, scripts, docs)
pyproject.toml     workspace members, dev dependencies and tool configuration
uv.lock            locked dependencies (commit this file)
.python-version    Python version used for development
```

`packages/market/pyproject.toml` holds the package's metadata and its own tool settings, so tools also work when run from that folder. To add a package, list it under `[tool.uv.workspace]` and extend the ruff, mypy and pytest paths in the root `pyproject.toml`.

## Tooling

| Purpose | Tool |
| --- | --- |
| Environment, dependencies, build | [uv](https://docs.astral.sh/uv/) with setuptools |
| Lint and format | Ruff |
| Type checking | mypy (strict) |
| Tests and coverage | pytest with pytest-cov (80% minimum) |

```bash
uv sync                    # create .venv and install dev dependencies
uv run pytest              # unit tests with coverage (skips integration tests)
uv run pytest -m integration --no-cov   # integration tests only
uv run ruff check .        # lint
uv run ruff format .       # format
uv run mypy                # type check
uv build --package equicast-market   # build sdist and wheel
```

Integration tests live under a package's `tests/integration/`. They are left out of the default run and the pre-commit hook, and run in CI.

## Releasing

`equicast-market` is not published to PyPI.

1. Bump `__version__` in `packages/market/src/equicast_market/__init__.py` and update the changelogs.
2. Publish a GitHub release tagged `v<version>`. The release workflow fails if the tag and version differ.

For the package itself, see its [development guide](../packages/market/docs/development.md).
