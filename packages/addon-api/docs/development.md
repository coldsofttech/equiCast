# Development

How to work on `equicast-addon-api`. For what it does, see [architecture](architecture.md).

## Layout

```text
src/equicast_addon_api/    the package
tests/unit/                fast tests
tests/integration/         builds the wheel
setup.py                   the Nuitka build
```

## Checks

Set up once with `uv sync` from the repository root, then run from `packages/addon-api`:

```sh
uv run pytest
uv run pytest -m integration --no-cov
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

Coverage must stay at 80% or more. The Windows access-list checks run only on Windows, and the file
mode checks only elsewhere; CI covers both.

## Rules to keep

- No runtime dependencies.
- Only the names in `__all__` are public. Changing one needs a new major version.
- The licence text never appears in a log or an error message.
- No network calls.

## Building and releasing

The version is `__version__` in `src/equicast_addon_api/__init__.py`. It follows semantic versioning
on its own, not the release tag.

```sh
uv build --package equicast-addon-api --wheel              # pure Python wheel
PYD_BUILD=1 uv build --package equicast-addon-api --wheel  # compiled with Nuitka, needs a C compiler
```

CI builds the compiled wheel to check it works. A release attaches the pure Python wheel and its
checksum to the GitHub release, after the `add-on` environment is approved. It is not published to
PyPI.
