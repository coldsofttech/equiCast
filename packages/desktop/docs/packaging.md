# Desktop packaging and releasing

How the `equicast-desktop` app is packaged and released. It is released as Windows downloads on
GitHub; nothing of it is published to PyPI.

## What is built

| Where | What you get | Built with |
|---|---|---|
| 64-bit Windows | `equicast-desktop-<version>-windows-x64.zip` (portable) | `python packages/desktop/scripts/build.py` |
| 64-bit Windows | the zip and `equicast-desktop-<version>-windows-x64-setup.exe` | `python packages/desktop/scripts/build.py --setup` |

For the build requirements, options, steps, setup behaviour and signing, see
[Desktop installer](installer.md).

## What goes into the app

The build makes compiled (Nuitka) wheels of `equicast`, `equicast-api` and `equicast-desktop`, then
freezes them with PyInstaller. The desktop wheel holds the compiled binary, `.pyi` stubs, the
settings and the built front end in `assets/`, and no `.py` sources. A wheel built without
`npm run build` has no front end. Names, the product GUID and the frozen libraries are in
`packages/desktop/installer/build.toml`, and the NSIS version is in `installer/tools.toml`.

The version is read from `__version__` in `packages/desktop/src/equicast_desktop/__init__.py`.

## Checks on every change

The `desktop-package` job in [ci.yml](../../../.github/workflows/ci.yml) builds the app and the
setup the same way a release does. It checks that the API and desktop wheels hold binaries and
stubs but no sources, and that the desktop wheel has the front end. It then
[installs, runs and uninstalls the setup](../../../.github/actions/test-setup/action.yml).

## Releasing

Publishing a GitHub release tagged `v<version>` runs
[release.yml](../../../.github/workflows/release.yml). The tag must equal the version of every
package, including `equicast-desktop`.

1. Bump `__version__` in each package under `packages/` and move the `[Unreleased]` changelog
   entries under the new version, in a pull request.
2. After it is merged, publish the GitHub release.
3. `desktop-build` builds the app and the setup, signs them if a certificate is configured, and
   installs and uninstalls the setup.
4. `desktop-attach` waits for approval of the `desktop` environment, then attaches the zip, the setup
   and `SHA256SUMS-desktop.txt` to the release.

### One-time set-up

1. Create the `desktop` environment (Settings > Environments) and add the people who must approve a
   release as required reviewers.
2. To sign releases, add the secrets `WINDOWS_SIGNING_PFX_BASE64` (the certificate, base64) and
   `SIGNING_PASSWORD`. Without both, the files are built unsigned.

### If a release fails

- **The tag does not match** a package version: delete the release and the tag, fix the versions in
  a pull request, and publish again.
- **The build or setup test failed:** nothing is attached. Fix the cause and re-run the failed jobs,
  or release a new version if the code must change.
