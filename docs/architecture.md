# Architecture

How the repository fits together. For day-to-day commands, see [development](development.md).

## Packages

equiCast is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/) with one lock file for every package.

| Package | What it does |
| --- | --- |
| `packages/core` | The application core: users, accounts, pies, holdings, transactions, imports and valuation, stored in a local SQLite file. Re-exports what an application needs from the other packages. Depends on every other package. See its [architecture](../packages/core/docs/architecture.md). |
| `packages/integrations` | Readers for broker and spreadsheet exports. Depends on no other package. See its [architecture](../packages/integrations/docs/architecture.md). |
| `packages/market` | Market data. See its [architecture](../packages/market/docs/architecture.md). |
| `packages/metrics` | Growth and risk figures calculated from a price history. Depends on `market`. See its [architecture](../packages/metrics/docs/architecture.md). |
| `packages/screener` | A local, searchable copy of market figures. Depends on `market` and `metrics`. See its [architecture](../packages/screener/docs/architecture.md). |

## How the packages fit together

The application talks to `core`, which owns the user's own data and builds on the other packages. `market` supplies data, `metrics` turns price histories into figures, `screener` keeps a local copy to search, and `integrations` reads broker files. The vendor is only ever reached through `market`. No package depends on `core`.

```mermaid
flowchart LR
    V[Yahoo Finance] --> M[equicast-market]
    F[broker files] --> I[equicast-integrations]
    M -->|prices, history, details| C[equicast core]
    I -->|trades, positions| C
    C -->|price history| R[equicast-metrics]
    R -->|figure or None| C
    M -->|provider functions, passed in by the app| S[equicast-screener]
    R -->|growth and volatility| S
    S <--> D[(screener database)]
    C <--> U[(user database)]
    C -->|screens and searches| S
    A[application] --> C
```

## Workflows

| Workflow | Runs on | Purpose |
| --- | --- | --- |
| `ci.yml` | Pull request, push to `main` | Lint, tests and builds. The final `ci` job gates on all of them. |
| `security.yml` | Pull request, push to `main`, weekly, manual | Semgrep scan. |
| `dependency-review.yml` | Pull request | Blocks newly added vulnerable dependencies. |
| `audit.yml` | Weekly, manual, `uv.lock` changes | Audits the locked dependencies. |
| `release.yml` | GitHub release published | Checks the tag and that the packages build. Nothing is published. |

Shared steps are composite actions under `.github/actions/`.
