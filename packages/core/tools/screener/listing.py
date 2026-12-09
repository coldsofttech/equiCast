#!/usr/bin/env python3
"""Rebuild the shipped listings: the securities the Screener starts from.

Writes TOML files under ``packages/core/src/equicast/screener/_listings``, one folder per region
and one file per type (``stocks.toml``, ``etfs.toml``, ``funds.toml``, ``indexes.toml``,
``currencies.toml``, ``futures.toml``, ``crypto.toml``). Review the diff and commit it. Needs the
network, and takes several minutes because requests are spaced out. Fetching from Yahoo Finance
needs ``yfinance`` (the market package's ``yfinance`` extra); if it is not installed the script
runs itself again under ``uv`` with it added, so nothing needs installing first.

Usage:
    uv run python packages/core/tools/screener/listing.py [--region REGION ...] [--type TYPE ...]
        [--index-pages N]

``--index-pages N`` also adds the first N pages (100 indexes each) of Yahoo's US index screener
to ``us/indexes.toml``, looking each one up for its full name and currency (about 2 seconds each).

``--region`` is ``all`` (the default), ``global``, ``us``, ``uk``, ``europe``, ``americas``,
``asia-pacific`` or ``middle-east-africa``; ``--type`` is ``all`` (the default), ``equity``,
``etf``, ``mutualfund``, ``index``, ``currency``, ``future`` or ``cryptocurrency``. Both take
several values and ignore case. Only the files for what you ask for are rewritten.

Indexes and futures are listed by hand below, each under the country of its market (``us``, ``uk``,
``europe`` and so on); ``global`` holds the currencies and cryptocurrencies, which belong to no
single country. Everything else comes from Yahoo Finance's screener. US stocks and ETFs on
the main exchanges have a market cap or fund size of at least $50M, and the largest US mutual funds
are included. Everywhere else takes the largest N per market, because Yahoo's size filter is in
each market's own currency. Cross-listings on other exchanges are left out, and mutual funds are
those Yahoo lists on the market's own exchange (often under a Morningstar code such as
``0P000024Y9.L``).
"""


def run() -> None:
    """Run the command line, which lives in the ``build`` folder beside this file."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build.cli import main

    main()


if __name__ == "__main__":
    run()
