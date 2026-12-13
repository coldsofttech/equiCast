# Architecture

How the repository fits together. For day-to-day commands, see [development](development.md).

## Packages

equiCast is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/) with one lock file for every package.

| Package | What it does |
| --- | --- |
| `packages/addon-api` | The contract between equiCast and licensed add-ons: base errors and licensing adapters. See its [architecture](../packages/addon-api/docs/architecture.md). |
| `packages/api` | The HTTP API: a thin FastAPI layer that checks input, signs users in and calls `equicast`. It holds no business logic. See its [architecture](../packages/api/docs/architecture.md). |
| `packages/core` | The application core: users, accounts, pies, holdings, transactions, imports and valuation, stored in a local SQLite file. See its [architecture](../packages/core/docs/architecture.md). |
| `packages/desktop` | The Windows app: a native window serving the React front end and the API from one local server. It holds no business logic. See its [architecture](../packages/desktop/docs/architecture.md). |

## How the packages fit together

Dependencies run one way: `desktop` uses `api`, and `api` uses `core` (the `equicast` distribution). `core` never imports either of them. An application can use `core` directly or over HTTP through `api`. `core` owns the user's own data. `equicast.market` supplies data, `core` turns price histories into growth and risk figures (`equicast.metrics`), `equicast.screener` keeps a local copy to search, and `equicast.integrations` reads broker files. At run time, the vendor is only reached through `equicast.market`.

```mermaid
flowchart LR
    V[Yahoo Finance] --> M[equicast.market]
    F[broker files] --> I[equicast.integrations]
    M -->|prices, history, details| C[equicast core]
    I -->|trades, positions| C
    M -->|provider functions, passed in by the app| S[equicast.screener]
    C -->|growth and volatility, passed in by the app| S
    S <--> D[(screener database)]
    C <--> U[(user database)]
    C -->|screens and searches| S
    A[other application] --> C
    W[desktop window] -->|HTTP| P[equicast api]
    A -->|HTTP| P
    P -->|calls| C
```

## Screener listings

The Screener starts from a list of securities shipped inside `core`, as TOML files in
`packages/core/src/equicast/screener/_listings`, one folder per region and one file per type.
[`packages/core/tools/screener/listing.py`](../packages/core/tools/screener/listing.py) rebuilds
them from Yahoo Finance and from hand-kept lists, with its helpers in `tools/screener/build/`. It is
a maintainer's script, not part of the wheel: run it by hand, review the diff and commit it.

```bash
uv run python packages/core/tools/screener/listing.py [--region REGION ...] [--type TYPE ...]
```

## Desktop installer

The installer belongs to the desktop package. `packages/desktop/scripts/build.py` drives it:

```mermaid
flowchart LR
    UI[front end build] --> W[compiled wheels of core, api, desktop]
    W -->|PyInstaller| F[equicast.exe and lib]
    F --> Z[portable zip]
    F -->|NSIS| S[setup.exe]
```

`packages/desktop/installer/` holds `build.toml` (names, product GUID, frozen libraries),
`tools.toml` (the NSIS version), `pyinstaller/` (the freeze spec) and `windows/` (the NSIS script).
See [Desktop installer](../packages/desktop/docs/installer.md).

## Workflows

| Workflow | Runs on | Purpose |
| --- | --- | --- |
| `ci.yml` | Pull request, push to `main` | Lint, tests and builds. The final `ci` job gates on all of them. |
| `security.yml` | Pull request, push to `main`, weekly, manual | Semgrep scan. |
| `dependency-review.yml` | Pull request | Blocks newly added vulnerable dependencies. |
| `audit.yml` | Weekly, manual, lock file changes | Audits the locked Python and front end dependencies. |
| `release.yml` | GitHub release published | Checks the tag, publishes `equicast` to PyPI and attaches the desktop setup and zip to the release, each after approval. |

Shared steps are composite actions under `.github/actions/`.

## Add-on screens

An installed add-on can bring its own screen into the desktop app. The app never scans folders in
the browser: Python finds the add-on, checks its license and serves its files.

1. The add-on has a `ui()` method returning `contract`, `folder`, `script`, `style` (optional) and
   `slots`. It raises when it is not licensed.
2. `GET /api/v1/addons/ui` lists the licensed screens, and `GET /api/v1/addons/ui/{name}/{path}`
   serves their scripts and stylesheets.
3. The script is an ES module exporting `contract` and
   `mount(element, {slot, props})`, which returns `{update(props), unmount()}`.
4. It bundles its own copy of React and any other library, and has no inline scripts or styles.

The current contract is `1`; an add-on built for another is ignored.

| Slot | Where | Props |
| --- | --- | --- |
| `holdings-heatmap` | Replaces the holdings heatmap of a pie or account | `holdings`, `instruments`, `money`, `request` (calls the API as the app does), `tools` (`buildTiles`, `treemap`) |
| `settings` | A card in App settings | none |
