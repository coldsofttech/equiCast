# Architecture

How the `equicast-desktop` package is put together. For running it, see the
[README](../README.md).

## Overview

The package has two parts: a small Python host that opens the window, and a React front end. The
host uses [Cornea Shell](https://pypi.org/project/cornea-shell/) to serve the built front end and
the [equicast-api](../../api/docs/architecture.md) routes from one local server. It holds no
business logic.

```mermaid
flowchart LR
    subgraph window[Desktop window]
        UI[React UI]
    end
    UI -->|/api/v1| S[Cornea Shell]
    S -->|serves| B[built front end]
    S -->|mounts| A[equicast_api]
    A -->|calls| E[equicast]
    E --> D[(user data and caches)]
```

The window is Windows only. On other systems the command prints an error and exits with code 1.

## Python host

```text
src/equicast_desktop/
  __init__.py    the version
  __main__.py    the command: arguments, output and exit code
  _app.py        builds the shell and connects it to the API
  _errors.py     the error raised when the UI cannot start
  _settings.py   paths, identity and window size
  _config/       app.desktop.toml and its loader
  ui/            the front end
```

Only `__main__.py` prints or picks exit codes.

### Start-up

1. `main()` reads `--dev`, `--no-window` and `--demo`. With `--demo`, `%LOCALAPPDATA%` points at a new
   temporary folder for the run, and installed add-ons are not loaded.
2. `equicast_api.embedded_api()` provides the `/v1` routes for as long as the app runs.
3. `_build_shell()` mounts them in Cornea, adds the API's error format, size limit and request log,
   and registers the `app_info` native action.
4. The shell runs until the window closes. With `--no-window` it prints a line with the address and
   a one-time start-up token, and runs until stopped.

### Where the front end comes from

| Mode | Source |
| --- | --- |
| Source checkout | `ui/dist`, written by `npm run build` |
| Compiled wheel | `assets/` beside the binary |
| `--dev` | the Vite dev server, proxied through Cornea |

Cornea only lets requests with its session cookie reach the API, so the API key is not needed inside
the window. Users still sign in. The content security policy forbids inline code; `--dev` uses
Cornea's relaxed development policy.

## Front end

React 19 in JavaScript and JSX, built with Vite and routed with `HashRouter`.

```text
src/equicast_desktop/ui/src/
  features/<feature>/   pages, components, hooks and utils of one feature
  shared/components/    components used by two or more features
  api/<domain>/         HTTP calls, all going through api/core/api.js
  charts/<chart>/       chart components and helpers
  hooks/  utils/        code used across features
  config/               tunable values, in *.config.json
  content/  icons/  logs/  styles/
```

Features do not import from each other, and components never call `fetch` directly. The build puts
each feature, the shared groups and third-party code into separate files (see `vite.config.js`).

## Packaging

With `PYD_BUILD=1`, `setup.py` compiles the package with Nuitka and copies the settings and the
built front end beside the binary. The Windows app and its setup are built from that wheel; see
[Desktop installer](installer.md).
