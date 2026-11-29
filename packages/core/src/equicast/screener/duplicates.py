"""Finding the same company listed on several exchanges, so the Screener shows it once."""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from equicast.screener.currencies import MINOR_DIVISORS

# Two listings are the same company when they share a name and their market caps, converted to
# dollars at the same moment, are this close; the rest of the gap is rounding and share classes.
CAP_TOLERANCE = 1.15
# A market cap of more than a billion times the dollars a stock trades in a day is not believable.
MIN_TURNOVER = 1e-9
_NOT_LETTERS = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class Listed:
    """What is known of one listing of a stock."""

    symbol: str
    name: str
    exchange: str
    currency: str
    price: float | None
    average_volume: float | None
    market_cap_usd: float


def _name_key(name: str) -> str:
    return _NOT_LETTERS.sub("", name.casefold())


def traded_dollars(item: Listed, rates: dict[str, float]) -> float:
    """Return what the listing trades in a day, on average, in US dollars; 0 if not known."""
    rate = rates.get(item.currency)
    if item.price is None or item.average_volume is None or rate is None:
        return 0.0
    return item.price * item.average_volume * rate / MINOR_DIVISORS.get(item.currency, 1)


def secondary_listings(items: Iterable[Listed], rates: dict[str, float]) -> set[str]:
    """Return the symbols of listings that are another exchange's copy of a company's main one.

    Listings with the same name and about the same market cap are one company. When they are on
    more than one exchange, the one that trades the most dollars a day is the main listing, and
    the others on a different exchange are copies. Share classes on the same exchange (such as
    two classes of one company) are all kept.
    """
    by_name: dict[str, list[Listed]] = {}
    for item in items:
        by_name.setdefault(_name_key(item.name), []).append(item)
    copies: set[str] = set()
    for group in by_name.values():
        if len(group) < 2:
            continue
        group.sort(key=lambda item: item.market_cap_usd)
        cluster: list[Listed] = []
        for item in group:
            # Each is compared with the one before, so a chain of close market caps is one company.
            if cluster and item.market_cap_usd > cluster[-1].market_cap_usd * CAP_TOLERANCE:
                copies |= _copies_in(cluster, rates)
                cluster = []
            cluster.append(item)
        copies |= _copies_in(cluster, rates)
    return copies


def _copies_in(cluster: list[Listed], rates: dict[str, float]) -> set[str]:
    if len({item.exchange for item in cluster}) < 2:
        return set()
    main = max(
        cluster,
        key=lambda item: (
            traded_dollars(item, rates),
            "." not in item.symbol,  # a plain ticker is the usual home listing
            item.market_cap_usd,
            item.symbol,
        ),
    )
    return {item.symbol for item in cluster if item.exchange != main.exchange}
