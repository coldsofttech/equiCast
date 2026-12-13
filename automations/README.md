# Automations

The code behind the repository's GitHub workflows. It needs only the Python standard library and the
`git` and `gh` command line tools.

| Folder | Workflow | Does |
| --- | --- | --- |
| `isin_override/` | `isin-override.yml` | Adds an ISIN to `pages/isin-overrides.json` by pull request |
| `labels/` | `labels.yml` | Creates or updates the labels in `.github/labels.json` |
| `common/` | | Shared helpers |

## ISIN override

On an `isin-missing` issue titled `[ISIN] TICKER.EXCHANGE: missing ISIN`, an owner, member or
collaborator replies `/isin` to accept the reported ISIN, or `/isin <ISIN>` to use another. The
repository must allow GitHub Actions to create pull requests.

## Run locally

Run from the repository root. Both automations change things on GitHub through `gh`.

```bash
python -m automations.labels
```

Tests make no network calls:

```bash
uv run python -m pytest automations/tests --no-cov
```
