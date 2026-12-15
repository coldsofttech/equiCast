# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- A `--demo` option starts the desktop app empty, without touching your data, and deletes it on exit.
- Importing a file shows its number of entries, progress and time left, with Cancel, and says when it fails or has nothing to import.

### Changed

- Importing a file is much faster.

### Fixed

- Instrument names show as soon as you review an import, and logos fill in from the top of the list.

## [0.1.0] - 2026-12-13

- Installers can activate a licence with `equicast.exe --activate-license FILE`, and uninstalling asks whether to remove Pro add-ons too.
- Compare a holding, pie or account against a market index with Pro; other comparisons stay free.
- Installed add-ons can bring their own screens, and the holdings heatmap shows the Pro options, locked without them.
- The free holdings heatmap shows your 30 largest holdings in balanced tile sizes, with the rest in Other.
- The pinned account title bar shows the account type and provider, and the risk chip has more space around it.

### Fixed

- Trades can be put in a pie, or moved out of one, and are no longer lost when saved outside the pie.
- Manually added trades on pence-priced holdings are now costed in pounds, not 100 times too high.

### Added

- Terms of use and a privacy statement; the desktop setup asks you to accept the terms.
- See each holding's risk level beside its stats, with the figures and reason behind it.
- The API gives a risk level from 1 to 7 for holdings, pies and accounts. Levels by composition and the biggest contributors need Pro.
- Unlock Pro features with a Trial or Pro license for your computer, from App settings.
- See how concentrated your sectors are, with a Well spread, Moderate or Concentrated label. The label is guidance, not advice. Industry breakdowns need Pro.
- With Pro, open a sector to see what is in it, and see your industries on their own card.
- Fund data shows when it was fetched, and is flagged when it may be out of date.
- A new `equicast-addon-api` package that licensed add-ons are built against.
- One repository for the library, the HTTP API and the Windows desktop app, released together under the Apache License 2.0.
- Automated linting, tests and builds on every change, including the Windows setup being installed and uninstalled.
- A check that flags breaking changes to the HTTP API.
- Security scans, dependency review and dependency audits, with monthly dependency updates.
- Releases that publish the library to PyPI and attach the desktop setup, portable zip and checksums, each after approval.
- Issue forms and a pull request template.
- The equiCast logo, app and tray icons, installer images and social preview, in dark and light.
- Guides to the repository's architecture and development, with contributing, support, security and conduct policies.
- Sample import files shared by the tests.

### Changed

- The Ex-dividend soon watchlist now needs Pro or a Trial.
- Sector allocation now includes what your funds hold, instead of counting them as "Other".

Changes to the packages are in their own changelogs: [core](packages/core/CHANGELOG.md),
[API](packages/api/CHANGELOG.md) and [desktop](packages/desktop/CHANGELOG.md).
