# Security Policy

## Supported versions

Only the latest release of the `equicast` library receives security fixes. It is the only package released to PyPI: its wheel also contains the integrations, market, metrics and screener packages.

## What is covered

Anything this repository ships: the `equicast` library and the packages built into it (`equicast-integrations`, `equicast-market`, `equicast-metrics` and `equicast-screener`). Please report problems in the packaged software here, not in the dependencies of it; those go to their own projects.

How the packages protect passwords, local data and the machine they run on is described in [docs/security.md](docs/security.md).

## Reporting a vulnerability

Please do **not** report vulnerabilities in public issues.

Use GitHub's private reporting: go to the **Security** tab of this repository and choose **Report a vulnerability**.

Include what you found, how to reproduce it, and the potential impact. You can expect an acknowledgement within a few days and updates as the fix progresses. Once a fix is released, we will credit you if you wish.
