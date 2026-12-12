# Contributing

Thanks for taking the time to contribute! By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Reporting bugs and requesting features

Open an issue using one of the provided forms. Search existing issues first. For security problems, do **not** open an issue; follow [SECURITY.md](SECURITY.md).

## Repository layout

One uv workspace holds the packages under `packages/`, each with its own `src/`, `tests/`, `docs/` and `CHANGELOG.md`:

| Package | What it is |
| --- | --- |
| `core` | The `equicast` library, including market data from Yahoo Finance and the Screener |
| `api` | The `equicast-api` HTTP API over the library |
| `addon-api` | The `equicast-addon-api` package that licensed add-ons are built against |
| `desktop` | The `equicast-desktop` Windows app: window, React front end and installer |

Repository docs are in `docs/`, and the changelog is the root `CHANGELOG.md`.

## Submitting changes

1. Fork the repository and create a branch from `main`.
2. Make your change, keeping it focused on one thing.
3. Set up with [uv](https://docs.astral.sh/uv/): `uv sync`, then `uv run pre-commit install --hook-type pre-commit --hook-type post-commit`.
4. Run the checks for what you changed (below) before you push.
5. Add an entry under `[Unreleased]` in `CHANGELOG.md` (one or two lines, written from a reader's point of view). Changes to a package go in that package's `packages/<name>/CHANGELOG.md` too.
6. Open a pull request and fill in the template.

## Checks by area

Run these from the repository root, only for what you changed.

| You changed | Run |
| --- | --- |
| Any Python | `uv run ruff check packages/<package>`, `uv run ruff format --check packages/<package>`, `uv run mypy` from `packages/<package>` and `uv run pytest packages/<package>/tests --no-cov` |
| The API (`packages/api`) | The Python checks above, then `uv run python packages/api/scripts/export_openapi.py` and commit `packages/api/docs/openapi.json` |
| The front end (`packages/desktop/src/equicast_desktop/ui`) | `npm ci`, `npm run lint`, `npm run format:check`, `npm test` and `npm run build` in that folder |
| The Windows setup (`packages/desktop/installer`, `scripts/build.py`) | `python packages/desktop/scripts/build.py --setup` (needs NSIS, Node and a C compiler), then run the setup and uninstall it |
| A workflow | `actionlint` passes (it runs in pre-commit) |
| Docs or the repository files | `uv run pre-commit run --files <files>` |

You need Windows to open the window, Node for front end work and NSIS to build the setup. See
[development](docs/development.md) and each package's `docs/` folder for the details.

## Pull request rules

- `main` is protected: changes land through pull requests that are squash-merged.
- Required checks must pass and the branch must be up to date.
- A code owner must review, and all conversations must be resolved.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/), for example `fix: handle empty input`.
