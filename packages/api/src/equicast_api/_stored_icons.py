"""The websites, and so the company icons, of holdings from the market database, without waiting."""

from __future__ import annotations


def stored_icon_websites(symbols: list[str]) -> dict[str, str]:
    """Return the stored website of each symbol that has one, by upper-case symbol.

    Nothing is fetched: a symbol with no stored instrument is queued for the background sync, and
    left out. If the database cannot be read the result is empty.
    """
    import logging

    from equicast_api._market_sync import get_market_sync

    try:
        icons: dict[str, str] = get_market_sync().icon_websites(symbols)
        return icons
    except Exception:
        logging.getLogger("equicast_api").warning("cannot read the market database", exc_info=True)
        return {}
