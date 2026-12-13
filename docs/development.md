# Development

## Layout

The repository is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/): one lock file and virtual environment for every package.

```text
packages/addon-api/    the equicast-addon-api package: the contract with licensed add-ons (src, tests)
packages/api/          the equicast-api package: the HTTP API (src, tests, scripts, docs)
packages/core/         the equicast package (src, tests, scripts, docs)
pyproject.toml     workspace members, dev dependencies and tool configuration
uv.lock            locked dependencies (commit this file)
.python-version    Python version used for development
```

`equicast-api` depends on `equicast` through the workspace, so both are installed together by `uv sync`.

Each package's `pyproject.toml` holds its metadata and its own tool settings, so tools also work when run from that folder. To add a package, list it under `[tool.uv.workspace]` and extend the ruff, mypy and pytest paths in the root `pyproject.toml`. Then add it to CI (see below).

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
uv build --package equicast       # build sdist and wheel
uv build --package equicast-api   # build the API package
```

The root `pyproject.toml` points ruff, mypy and pytest at `packages/core`. For `packages/api`, run the tools from its folder so its own settings apply (for example `cd packages/api && uv run pytest`).

Integration tests live under a package's `tests/integration/`. They are left out of the default run and the pre-commit hook, and run in CI.

## CI

[ci.yml](../.github/workflows/ci.yml) works out what changed and calls two reusable workflows. [ci-packages.yml](../.github/workflows/ci-packages.yml) runs lint, tests, integration tests, a build and a compiled build once per package, using a `package` matrix; [ci-desktop.yml](../.github/workflows/ci-desktop.yml) runs the desktop jobs. The desktop app is Windows only, so it has its own jobs: Python and front-end lint and tests, then the compiled wheels, the setup and an install and uninstall check. Tests run on every supported Python version on Linux, and on the oldest one on Windows and macOS. The `repo lint` job checks everything outside `packages/`, and `ci` is the single required check.

To add a package to CI, add it to each `package` matrix and add its `pytest-<name>` hook to the `SKIP` list of `repo lint`.

## Releasing

`equicast` is published to PyPI, as compiled wheels that bundle the other three packages. The desktop app is attached to the same release as a zip and a setup. `equicast-addon-api` has its own version and its wheel is attached to the release too, after the `add-on` environment is approved. The others are not released on their own. `equicast-api` is not part of the release workflow yet.

1. Bump `__version__` in each package's `__init__.py` and update the changelogs. The packages share one release tag, so their versions must match, except `equicast-addon-api`, which follows semantic versioning on its own.
2. Publish a GitHub release tagged `v<version>`. The release workflow fails if the tag differs from any package's version, then builds the compiled `equicast` wheels (Linux x86-64 and ARM, Windows, macOS Intel and Apple silicon; Python 3.14 and 3.15), publishes them to PyPI and attaches them to the release.

Publishing uses PyPI trusted publishing from the `core` environment, which needs approving in the repository settings. The desktop files are attached after the `desktop` environment is approved. The setup is signed if the `SIGNING_PASSWORD` and `WINDOWS_SIGNING_PFX_BASE64` secrets exist.

For each package, see its development guide: [core](../packages/core/docs/development.md) and [api](../packages/api/docs/development.md), [addon-api](../packages/addon-api/docs/development.md) and [desktop](../packages/desktop/docs/development.md).

## Testing the Pro add-ons locally

With `equiCast-Premium` and `equiCast-Entitlements` checked out beside this repository:

```sh
python scripts/dev/local.py             # build the wheels and install the Pro bundle into .venv
python scripts/dev/local.py --remove    # uninstall it
```

Building needs a C compiler, Node for the add-on screens, and access to the private repositories. `uv sync` removes the installed
packages, so run the script again afterwards.
