# Add-ons and licensing

Pro features come from separate add-on packages. equiCast works without them; with an add-on
installed, a license bound to the device unlocks it. Licenses are issued on request.

## Add-ons

Add-ons installed with pip are found automatically. To also load them from a folder of unpacked
packages (with their metadata), call `use_addons_dir` before using them:

```python
from pathlib import Path

from equicast import use_addons_dir

use_addons_dir(Path("addons"))
```

| Name | Notes |
|---|---|
| `use_addons_dir(path)` | Searched after the pip-installed add-ons. A missing folder is ignored. Only pass a folder you trust: the code in it runs as part of equiCast |

An add-on that fails to load counts as not installed.

## Licenses

```python
from equicast import license_status, request_license, set_license

request = request_license("trial")  # or "pro"
print(request.email, request.subject, request.message)  # send this to ask for a license

info = set_license(token)  # the license you were sent
print(info.active, info.type, info.status, info.expires)

for feature in license_status().features:
    print(feature.name, feature.unlocked)
```

| Name | Returns | Raises |
|---|---|---|
| `license_status()` | `LicenseInfo` | Nothing |
| `set_license(token)` | `LicenseInfo`. Trial or Pro is read from the license | `NoAddonsError` without add-ons; `LicenseError` if it unlocks none of them on this device, and nothing is installed |
| `remove_license()` | `LicenseInfo` | `NoAddonsError` without add-ons |
| `request_license(license_type)` | `LicenseRequest` for `"trial"` or `"pro"`. Works without add-ons; sends nothing | `ValidationError` for another type |

The installed license is kept in `license.json`, in the folder of the default database
(`default_db_path()`), even if `EquiCast` was given another database.

| Type | Fields |
|---|---|
| `LicenseInfo` | `addons_installed`, `active` (unlocks at least one add-on), `type=None` (`trial` or `pro`), `status=None` (such as `ok` or `expired`), `detail=""`, `expires=None`, `features=()`, `types=()` |
| `LicensedFeature` | `id`, `name`, `unlocked` |
| `LicenseType` | `id`, `name`: a kind of license that can be requested |
| `LicenseRequest` | `type`, `device_hash` (this device's ID), `email`, `subject`, `message` |

## Pro risk insights

`risk_insights(found)` adds the value by level and the biggest contributors to a pie or account
risk; see [Risk levels](risk.md#how-a-pie-or-account-is-rated).

`equicast.watchlists.ex_dividends_soon` needs the `watchlists` add-on; see
[Watchlists](watchlists.md).

## Pro diversification insights

```python
from equicast import diversification_insights, diversify

insights = diversification_insights(diversify(values, market))
if insights:
    print(insights["sectors"], insights["contributors"], insights["industries"])
```

`diversification_insights(found)` takes a [`Diversification`](valuation.md#looking-through-funds)
and returns a dictionary with the `sectors` measures, the `contributors` per sector and the
`industries` section. It returns `None` without a licensed add-on, or if the add-on fails.

## Pro heatmap figures

```python
from equicast import heatmap_insights

found = heatmap_insights(["MSFT", "VWRL.L"], facts, history, risk_level)
if found is not None:
    print(found["MSFT"]["day"], found["MSFT"]["risk_level"])
```

`heatmap_insights(symbols, facts, history, risk_level)` needs the `heatmap` add-on. The three
functions you pass are each called with a symbol:

| Argument | Returns |
|---|---|
| `facts` | A dictionary with `quote_type`, `sector` and `industry` |
| `history` | The symbol's price history, such as `MarketSearch.history` |
| `risk_level` | The risk level from 1 to 7, or `None` |

It returns a dictionary by symbol with `fund`, `sector`, `industry`, `risk_level` and the `day`,
`month` and `year` price returns in %. A `MarketDataError` or `ValueError` from your functions
leaves that figure empty. It returns `None` without a licensed add-on, or if the add-on fails.

## Pro index comparison

Comparing a holding, pie or account with a market index needs the `benchmark` add-on.

```python
from equicast import benchmark_available, benchmark_history

if benchmark_available():
    bars = benchmark_history("^GSPC", my_history)
```

| Name | Notes |
|---|---|
| `benchmark_available()` | Whether a licensed add-on is installed |
| `benchmark_history(symbol, history)` | What your `history(symbol)` returns, or `None` without a licensed add-on. Errors from `history` are passed on |

## Add-on screens

An add-on can bring its own screen for an app to load.

```python
from equicast import addon_ui, addon_ui_file

for ui in addon_ui():
    print(ui.name, ui.slots, addon_ui_file(ui.name, ui.script))
```

| Name | Notes |
|---|---|
| `addon_ui()` | The screens of the licensed add-ons, as a tuple of `AddonUi`. Add-ons built for another version of the screen contract, or without their script file, are left out |
| `addon_ui_file(name, path)` | The path of a `.js` or `.css` file inside that add-on's screen folder, or `None` |
| `AddonUi` | `name`, `folder`, `script`, `style` (empty if none), `slots` (the places the screen fills) |

To provide a screen, an add-on has a `ui()` method returning a dictionary with `contract` (`1`),
`folder`, `script`, `slots` and optionally `style`, and raises when it is not licensed.
