# Security Policy

## Supported versions

Only the latest release receives security fixes.

## What is covered

Anything this repository ships: the `equicast` library on PyPI, and the desktop app with the HTTP API inside it, as the Windows setup and portable zip published with each release. Please report problems in the packaged software here, not in the dependencies of it; those go to their own projects.

How passwords, local data and the machine they run on are protected is described in the security guides for [core](packages/core/docs/security.md) and [desktop](packages/desktop/docs/security.md).

## Reporting a vulnerability

Please do **not** report vulnerabilities in public issues.

Use GitHub's private reporting: go to the **Security** tab of this repository and choose **Report a vulnerability**.

Include what you found, how to reproduce it, and the potential impact. You can expect an acknowledgement within a few days and updates as the fix progresses. Once a fix is released, we will credit you if you wish.
