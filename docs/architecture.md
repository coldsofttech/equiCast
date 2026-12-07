# Architecture

How the repository fits together. For day-to-day commands, see [development](development.md).

## Packages

equiCast is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/) with one lock file for every package.

| Package | What it does |
| --- | --- |
| `packages/market` | Market data. See its [architecture](../packages/market/docs/architecture.md). |
| `packages/metrics` | Growth and risk figures calculated from a price history. Depends on `market`. See its [architecture](../packages/metrics/docs/architecture.md). |

## Workflows

| Workflow | Runs on | Purpose |
| --- | --- | --- |
| `ci.yml` | Pull request, push to `main` | Lint, tests and builds. The final `ci` job gates on all of them. |
| `security.yml` | Pull request, push to `main`, weekly, manual | Semgrep scan. |
| `dependency-review.yml` | Pull request | Blocks newly added vulnerable dependencies. |
| `audit.yml` | Weekly, manual, `uv.lock` changes | Audits the locked dependencies. |
| `release.yml` | GitHub release published | Checks the tag and that the packages build. Nothing is published. |

Shared steps are composite actions under `.github/actions/`.
