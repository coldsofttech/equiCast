# equicast-desktop

The equiCast window. It opens the app as a native Windows program, with the HTTP API built in, so
there is nothing else to start and no server to set up. It is shipped in the Windows installer
rather than on PyPI.

## What it does

- **One window for the whole app**: your accounts, holdings, pies and market data, in a native
  window instead of a browser tab.
- **Nothing else to run**: the API starts with the window and is only reachable from the app.
- **Browser mode**: with `--no-window` it only serves the app and prints the address, so you can use
  a browser instead.
- **Windows only**: on any other system the app says so and exits. The CLI and the API work
  everywhere.

## Install

The desktop package is part of the equiCast workspace. From the repository root, `uv sync` installs
it with the rest. It needs Python 3.14 or newer and, to open the window, Windows.

The setup installs equiCast for you alone, or for everyone with administrator rights. When you
uninstall it, your data is kept unless you choose to remove it. No release is published yet;
to build the setup yourself, see [Desktop installer](../../docs/installer.md).

## Run it

```bash
uv run equicast-desktop              # open the window
uv run equicast-desktop --no-window  # serve only, and print the address for a browser
uv run equicast-desktop --dev        # hot reload for working on the front end (needs Node)
```

## Settings

The window's title, loading screen and where it looks for the front end are in
`src/equicast_desktop/config/app.desktop.toml`.

## More

- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
