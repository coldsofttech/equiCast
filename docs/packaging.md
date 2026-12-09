# Core packaging and releasing

How the `equicast` library is packaged and released to PyPI. Only the core is released: the integrations, market, metrics and screener packages are built into its wheel, so they have no PyPI releases of their own.

## What is built

| Where | What you get | Built with |
|---|---|---|
| 64-bit Windows, Linux or macOS with Python 3.11.5 or newer | the `equicast` compiled wheels on PyPI (no sdist) | `PYD_BUILD=1 uv build --wheel --package equicast` |

The core has no installer.

## The PyPI package: `equicast`

The distribution is named `equicast`. One wheel holds five importable packages: `equicast` and the four it bundles, `equicast_integrations`, `equicast_market`, `equicast_metrics` and `equicast_screener`. Each is compiled into its own binary (`<name>.<tag>.pyd` on Windows, `<name>.<tag>.so` elsewhere), with a folder of the same name beside it holding `.pyi` type stubs, a `py.typed` marker and the settings, templates and database migrations the package reads from disk. The stub folders have no `__init__.py`, so Python loads the binaries. The wheel holds no `.py` sources except the database migrations. It has no command and no extras, and it supports Python 3.11.5 to 3.15.

Because the four packages are inside the wheel, `packages/core/pyproject.toml` lists only their third-party dependencies (`alembic`, `diskcache`, `sqlalchemy` and `yfinance`). The workspace packages themselves are in its `dev` dependency group, so development and tests use the source.

```bash
PYD_BUILD=1 uv build --wheel --package equicast   # dist/equicast-<version>-<tag>.whl
uvx twine check --strict dist/*                   # the metadata PyPI will show
```

The build backend is setuptools. With `PYD_BUILD=1`, `packages/core/setup.py` compiles each of the five packages with Nuitka (it needs a C compiler) and generates the stubs with mypy's `stubgen`; the steps live in `packages/core/build_support/`. Without it the package builds as plain Python, so local development, editable installs and coverage are unaffected. The name comes from `packages/core/pyproject.toml`, and the version is read from `__version__` in `packages/core/src/equicast/__init__.py`. The description on PyPI is `packages/core/README.md`. Nuitka supports Python 3.15 only experimentally.

The `build` and `build-compiled` jobs in `ci.yml` run on every change. The compiled job builds the wheel with cibuildwheel, smoke tests it, and checks that it holds a compiled binary and stubs for every one of the five packages and no `.py` sources other than the migrations, so a release never meets a build problem for the first time.

Users install it with `pip install equicast` or `uv add equicast`.

## Releasing to PyPI

Publishing a GitHub release runs `release.yml`, and the tag decides what is released:

| Tag | Releases | Environment |
|---|---|---|
| `v<version>` | the library, `equicast`, on PyPI as compiled wheels (no sources) | `core` |

The tag must equal the version of every package under `packages/`, for example `v0.1.0`, because the wheel bundles them all and its smoke test checks that they share one version.

1. Bump `__version__` in each package under `packages/` and move the `[Unreleased]` entries in the root `CHANGELOG.md` under the new version, in a pull request.
2. After it is merged, publish a GitHub release tagged `v<version>`.
3. `release.yml` sees the `v` prefix and runs three jobs:
   - **`check-tag`** checks the tag equals the version of `equicast` and of each bundled package (it fails if any differ). **`core-build`** then builds one wheel per OS, architecture and Python version with cibuildwheel, as parallel jobs (Linux x86-64 and arm64, Windows, and macOS Intel and Apple silicon, for Python 3.11 to 3.15). Each wheel gets a short smoke test (`packages/core/scripts/wheel_smoke.py`) that checks the compiled binary loads, reports the right version, loads the four bundled packages and signs in a user in a throwaway database. The unit tests are not repeated, because every pull request already runs them on the source.
   - **`core-publish`** runs in the `core` environment, so it waits for a reviewer's approval. It publishes the files to PyPI, then attaches them to the GitHub release.
4. Check the new version on PyPI and install it in a clean environment: `uv run --with equicast==<version> python -c "import equicast; print(equicast.__version__)"`.

Publishing uses [trusted publishing](https://docs.pypi.org/trusted-publishers/), so no API token is stored, and only the publish job gets the `id-token` permission.

### One-time set-up

1. On PyPI, add a trusted publisher for the `equicast` project: this repository, workflow `release.yml` and environment `core`.
2. Create the `core` environment (Settings > Environments) and add the people who must approve a release as required reviewers.

### If a release fails

- **The tag does not match** a package version: delete the release and the tag, fix the versions in a pull request, and publish again.
- **Publishing was refused:** the trusted publisher on PyPI does not match the workflow or environment above.
- **PyPI never accepts a version twice**, even after deleting it. If a version went out wrong, fix it and release the next one.
