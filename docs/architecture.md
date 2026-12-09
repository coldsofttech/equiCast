# Architecture

How the repository fits together. For day-to-day commands, see [development](development.md).

## Packages

equiCast is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/) with one lock file for every package.

| Package | What it does |
| --- | --- |
| `packages/core` | The application core: users, accounts, pies, holdings, transactions, imports and valuation, stored in a local SQLite file. See its [architecture](../packages/core/docs/architecture.md). |

## How the packages fit together

The application talks to `core`, which owns the user's own data and builds on the other packages. `equicast.market` supplies data, `core` turns price histories into growth and risk figures (`equicast.metrics`), `equicast.screener` keeps a local copy to search, and `equicast.integrations` reads broker files. The vendor is only ever reached through `equicast.market`.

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
