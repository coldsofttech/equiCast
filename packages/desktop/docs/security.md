# Desktop security

How the `equicast-desktop` app protects the window, your data and the release files. Passwords and
local data are handled by the core library; see [Core security](../../core/docs/security.md). To
report a vulnerability, see [SECURITY.md](../../../SECURITY.md).

## The window and its server

- **One local server.** [Cornea Shell](https://pypi.org/project/cornea-shell/) serves the front end
  and the API together.
- **Session cookie.** Only requests with the shell's session cookie reach the API, so the window
  needs no API key.
- **Users still sign in.** The sign-in token is sent as a bearer token on API calls, is not written
  to browser storage, and the session ends after the idle time.
- **Content security policy.** Inline code is forbidden. The front end uses no `innerHTML` or
  `dangerouslySetInnerHTML`, and ESLint (`security`, `no-unsanitized`) checks for unsafe patterns.
- **API protections.** The API limits the request body size, adds security headers and never returns
  the text of an unexpected error. See [API architecture](../../api/docs/architecture.md).

## Options that open it up

- `--no-window` prints the address with a one-time start-up token so a browser can be used. Treat
  that line as a secret and do not paste it into logs or issues.
- `--dev` is for development only: it proxies the Vite dev server and uses a relaxed content
  security policy.

## Local data

Your data stays in `%LOCALAPPDATA%\ColdSoft Technologies\equiCast`. Uninstalling keeps it unless you
agree to remove it (or pass `/PURGE`). The database is not encrypted, so protect your Windows
account. The browser storage of the window holds only display choices, such as the theme and sort
order. Market data comes from a third party and is not verified.

## Release files

- Releases attach `SHA256SUMS-desktop.txt`; compare it with your download.
- The app and setup are signed only when a signing certificate is configured. The key is written to
  the runner for the build and removed afterwards.
- The setup installs for the current user by default; "all users" needs administrator rights.

## Supply chain

Python dependencies are locked in the root `uv.lock` and front end dependencies in the UI's
`package-lock.json`; PyInstaller and NSIS versions are pinned. Dependabot covers dependencies (not
the NSIS pin), [audit.yml](../../../.github/workflows/audit.yml) audits both lock files,
[security.yml](../../../.github/workflows/security.yml) runs Semgrep on the package and
[dependency review](../../../.github/workflows/dependency-review.yml) blocks vulnerable additions
on pull requests.

## Rules to keep

- Keep every protection on unless the maintainer says otherwise, and document a new one here.
- Never log or show a password, security answer or token.
- No inline scripts or styles, `innerHTML` or `dangerouslySetInnerHTML`.
- Explain any `# noqa`, `# nosemgrep` or `eslint-disable` with a reason in the comment.
