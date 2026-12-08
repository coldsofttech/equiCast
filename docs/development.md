# Development

## Layout

The repository is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/): one lock file and virtual environment for every package.

```text
packages/market/   the equicast-market package (src, tests, scripts, docs)
packages/metrics/  the equicast-metrics package (src, tests, scripts, docs)
packages/screener/ the equicast-screener package (src, tests, scripts, tools, docs)
pyproject.toml     workspace members, dev dependencies and tool configuration
uv.lock            locked dependencies (commit this file)
.python-version    Python version used for development
```

Each package's `pyproject.toml` holds its metadata and its own tool settings, so tools also work when run from that folder. To add a package, list it under `[tool.uv.workspace]` and extend the ruff, mypy and pytest paths in the root `pyproject.toml`.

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
uv build --package equicast-market   # build sdist and wheel (or equicast-metrics, equicast-screener)
```

Integration tests live under a package's `tests/integration/`. They are left out of the default run and the pre-commit hook, and run in CI.

## Releasing

The packages are not published to PyPI.

1. Bump `__version__` in each package's `__init__.py` and update the changelogs. The packages share one release tag, so their versions must match.
2. Publish a GitHub release tagged `v<version>`. The release workflow fails if the tag differs from any package's version.

For each package, see its development guide: [market](../packages/market/docs/development.md), [metrics](../packages/metrics/docs/development.md) and [screener](../packages/screener/docs/development.md).
