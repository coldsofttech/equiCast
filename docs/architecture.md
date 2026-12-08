# Architecture

How the repository fits together. For day-to-day commands, see [development](development.md).

## Packages

equiCast is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/) with one lock file for every package.

| Package | What it does |
| --- | --- |
| `packages/integrations` | Readers for broker and spreadsheet exports. Depends on no other package. See its [architecture](../packages/integrations/docs/architecture.md). |
| `packages/market` | Market data. See its [architecture](../packages/market/docs/architecture.md). |
| `packages/metrics` | Growth and risk figures calculated from a price history. Depends on `market`. See its [architecture](../packages/metrics/docs/architecture.md). |
| `packages/screener` | A local, searchable copy of market figures. Depends on `market` and `metrics`. See its [architecture](../packages/screener/docs/architecture.md). |

## How the packages fit together

The application asks `market` for data, `metrics` turns price histories into figures, and `screener` keeps a local copy to search. The vendor is only ever reached through `market`.

```mermaid
flowchart LR
    V[Yahoo Finance] --> M[equicast-market]
    M -->|prices, history, details| A[equiCast app]
    A -->|price history| R[equicast-metrics]
    R -->|figure or None| A
    M -->|provider functions, passed in by the app| S[equicast-screener]
    R -->|growth and volatility| S
    S <--> D[(screener database)]
    A -->|screens and searches| S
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
