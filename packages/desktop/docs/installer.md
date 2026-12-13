# Desktop installer

`packages/desktop` builds the Windows app and its setup. The release workflow builds both and attaches them to the GitHub release once the `desktop` environment is approved.

## Requirements

- Windows 10 or 11
- [uv](https://docs.astral.sh/uv/) and Python 3.15
- Node.js, for the front end
- A C compiler for Nuitka (it offers to download one)
- NSIS, for `--setup` (version in `installer/tools.toml`)

## Build

From the repository root:

```bash
python packages/desktop/scripts/build.py          # portable zip
python packages/desktop/scripts/build.py --setup  # zip and setup.exe
```

| Option | Does |
| --- | --- |
| `--setup` | Also build the NSIS setup |
| `--no-build` | Reuse the wheels already in `--wheels` |
| `--wheels DIR` | Folder for the wheels and results (default `dist/`) |
| `--python X.Y` | Python version of the app (default 3.15) |

The results are `dist/equicast-desktop-<version>-windows-x64.zip` and `...-setup.exe`.

## How it works

1. Build the front end, then compiled (Nuitka) wheels of `equicast`, `equicast-api` and
   `equicast-desktop`.
2. Install them into `.freeze/venv` with the dependencies and PyInstaller pinned in `uv.lock`
   (PyInstaller is in the desktop package's `installer` group).
3. Freeze with `installer/pyinstaller/equicast.spec`: `equicast.exe` and `lib/`.
4. Zip the folder and, with `--setup`, wrap it with `installer/windows/setup.nsi`.

Names, the product GUID and the frozen libraries are in `installer/build.toml`. Never change the
GUID after the first release.

## Setup behaviour

- Installs for the current user by default; "all users" needs administrator rights.
- Adds a Start menu folder and, if chosen, a desktop shortcut.
- Uninstall removes only what setup installed. Your data in
  `%LOCALAPPDATA%\ColdSoft Technologies\equiCast` stays unless you agree to remove it.
- Silent use: `setup.exe /S [/allusers | /currentuser] [/DESKTOP] [/D=C:\folder]` and
  `uninstall.exe /S [/PURGE]` (`/PURGE` also removes your data).

## Add-ons

Add-ons are loaded from `addons\` in the install folder. An add-on installer:

- finds the app through `HKCU` or `HKLM` `Software\ColdSoft Technologies\equiCast`
  (`InstallLocation`, `Version`, 64-bit view),
- unpacks its wheels into `addons\` and writes its uninstaller to `addons\uninstall.exe`,
- shows the end user licence agreement in `installer/EULA.txt` (`eula` in `installer/build.toml`) and
  keeps a copy in the app folder, beside the Apache `LICENSE.txt`;
- can activate a licence with `equicast.exe --activate-license FILE` (exit code 1 and the reason on
  stderr if it is not valid).

Uninstalling the app asks whether to run `addons\uninstall.exe` too. Silently, add-ons are kept
unless you pass `/ADDONS`.

`equicast.exe` has no console, so its output shows only when redirected, for example
`equicast.exe --version | more`.

## Signing

Set `SIGN_PFX` and `SIGN_PASSWORD` to sign the app and the setup with `signtool`. Without them the
files are unsigned. `SIGN_TIMESTAMP_URL` changes the timestamp server and `SIGN_TRUSTED=1` also
verifies the signature.
