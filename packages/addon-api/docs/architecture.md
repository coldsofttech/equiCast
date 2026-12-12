# Architecture

`equicast-addon-api` (import `equicast_addon_api`) is the contract between equiCast and its licensed
add-ons. It is pure Python with no dependencies, so installing an add-on does not pull in the
application. It makes no network calls, never imports an add-on and does not decide what a licence
unlocks.

## Overview

```text
equiCast (host or client object)          add-on
        |  implements LicensingSource        |  calls host_licensing(host, addon_id)
        +------------> equicast_addon_api <--+
                        Licensing -> JsonSettings -> licensing.json
```

## Modules

Everything is private; the public names are re-exported by `equicast_addon_api`.

| Module | Holds |
| --- | --- |
| `_errors` | `AddonError` and `AddonLicenseError`, the base errors add-on errors derive from |
| `_source` | `LicensingSource`, what the host and client objects provide |
| `_licensing` | `Licensing`, the four questions licensing asks |
| `_adapters` | `host_licensing` and `client_licensing` |
| `_settings/_store` | `JsonSettings`, and the empty store used without a host |
| `_settings/_files` | Reading, atomic writing and backing up the file |
| `_settings/_lock` | The lock shared by threads and processes |
| `_settings/_permissions` | Restricting a file to its owner |
| `_settings/_retry` | Retrying what Windows refuses while a file is open |

## Contract with add-on builds

The add-on build reads these names, so changing them needs a new major version:

```toml
[host]
api                = "equicast-addon-api>=0.1,<2"
error_base         = "equicast_addon_api:AddonError"
license_error_base = "equicast_addon_api:AddonLicenseError"
host_adapter       = "equicast_addon_api:host_licensing"
client_adapter     = "equicast_addon_api:client_licensing"
entry_point_group  = "equicast.addons"
```

## What the product provides

Both the host object given to an add-on and the client object a licence is set on follow
`LicensingSource`:

| Member | Answers |
| --- | --- |
| `settings_path: Path` | The JSON file that holds the licence text |
| `revoked_license_ids() -> frozenset[str]` | Licence ids that have been revoked |
| `features_enabled() -> bool` | `False` turns paid features off; Free features keep working |
| `trusted_now() -> datetime \| None` | A timezone-aware time the user cannot wind back, or `None` for the local clock |

The adapters return a `Licensing` object with `settings()`, `revoked_license_ids()`, `enabled()` and
`trusted_now()`. Errors raised by the source pass through. A `None` host means Free, with empty
settings that ignore writes.

## Settings file

`settings()` returns a `JsonSettings` store with `get(key, default=None)`, `set(key, value)` and
`reset(key)`. All add-ons share it, so a bundle's licence is set once.

- A missing file means no licence. It is not an error.
- Writes are atomic and take `<name>.lock`, so concurrent writers do not lose changes.
- The file is readable by its owner only: mode `600`, or on Windows an access list with one entry.
- A damaged file is kept as `<name>.bak`, restricted the same way, before the next write.

The package does not protect the licence from its owner, who can edit or delete the file. The
licence's signature does that.
