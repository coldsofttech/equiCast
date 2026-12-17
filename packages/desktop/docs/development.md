# Development

How to work on the `equicast-desktop` package (`packages/desktop`). For how it is built, see
[architecture](architecture.md).

## Layout

```text
src/equicast_desktop/      the Python host
src/equicast_desktop/ui/   the front end, with its tests beside the sources
tests/                     unit/ and integration/ tests of the host and build scripts
scripts/                   build.py and its helpers
installer/                 PyInstaller and NSIS files
setup.py                   compiles the package with Nuitka when PYD_BUILD=1
CHANGELOG.md               what changed in each release
```

The package is a member of the workspace in the repository root, so the root `uv.lock` locks its
Python dependencies. The front end has its own `package-lock.json`.

## Requirements

- Windows 10 or 11, to open the window
- [uv](https://docs.astral.sh/uv/) and Python 3.14 or newer
- Node.js 26 or newer

## Set up and run

```bash
uv sync --locked                                  # from the repository root
npm ci --prefix packages/desktop/src/equicast_desktop/ui
npm run build --prefix packages/desktop/src/equicast_desktop/ui
uv run equicast-desktop                           # open the window
```

For hot reload while working on the front end, no build is needed:

```bash
uv run equicast-desktop --dev
```

## Checks

Run only what your change touches. CI runs all of these on Windows.

### Python

From `packages/desktop`:

```bash
uv run pytest tests/unit --no-cov            # unit tests
uv run pytest -m integration tests --no-cov  # integration tests (Windows)
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

The pytest settings require 80% coverage, so a run of a few tests fails on coverage unless you pass
`--no-cov`. Integration tests are left out of the default run, and the window test is skipped until
the front end is built.

### Front end

From `packages/desktop/src/equicast_desktop/ui`:

```bash
npm test                 # Vitest, once
npm run coverage         # with coverage (80% minimum)
npm run lint             # ESLint
npm run format:check     # Prettier
```

Pass a path to run some tests only, such as `npm test -- src/features/auth`.

## Changing the front end

- Put code under its feature; move a component to `shared/components/` once a second feature uses
  it. Add a new feature to `FEATURES` in `vite.config.js`.
- One component per file, with named exports and its test and CSS beside it.
- Keep HTTP calls in `api/<domain>/` and tunable values in `config/*.config.json` (merged by `config/config.js`).
- No inline scripts or styles, `innerHTML` or `dangerouslySetInnerHTML`.
- Keep controls labelled and usable from the keyboard, and respect reduced motion.

## Rules to keep

- Business logic stays in `equicast` and `equicast-api`; the host only opens the window and serves.
- Only the command and `__version__` are public; other names start with an underscore.
- Import modules inside the function or under `TYPE_CHECKING`.
- Aim for source files of 200 lines or fewer; 300 is the limit.
- Record changes in the `[Unreleased]` section of `CHANGELOG.md`.

## Building and releasing

See [Desktop installer](installer.md) to build the app and
[Packaging and releasing](packaging.md) for the release steps. See also [Testing](testing.md) and
[Security](security.md).
