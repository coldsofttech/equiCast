"""The members of the built-in lists that come from the Screener and the vendor."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from datetime import date

    from equicast.screener import ScreenerStore


def screener_picks(store: ScreenerStore, key: str, period: str = "day") -> list[str]:
    """Return the symbols of ``winners``, ``losers``, ``high``, ``low`` or ``yield``.

    They are ranked on the figures of the last Screener refresh. Periods longer than a day, and
    the year's high and low, only cover securities whose chart is downloaded.

    Raises:
        KeyError: If the key names no such list.
    """
    from equicast.screener import ScreenFilter
    from equicast.watchlists._builtins._rank import _pick_movers, _pick_near
    from equicast.watchlists._builtins._settings import _setting

    floor = _setting("min_market_cap")
    if key in ("winners", "losers"):
        falling, limit = key == "losers", int(_setting("movers"))
        if period != "day":
            return _pick_movers(store.charted(floor), period, falling, limit)
        page = store.query(
            ScreenFilter(
                market_cap_min=floor,
                sort="change",
                ascending=falling,
                size=limit,
                change_max=0.0 if falling else None,
                change_min=None if falling else 0.0,
            )
        )
    elif key == "yield":
        page = store.query(
            ScreenFilter(
                market_cap_min=floor,
                dividend_yield_min=_setting("high_dividend_yield"),
                sort="dividend_yield",
                size=int(_setting("yield_rows")),
            )
        )
    else:
        high = {"high": True, "low": False}[key]
        near, limit = _setting("near_percent"), int(_setting("near_rows"))
        return _pick_near(store.charted(floor), high, near, limit)
    return [row.symbol for row in page.rows]


def ex_dividends_soon(
    symbols: Iterable[str], ex_dividend: Callable[[str], str], today: date
) -> dict[str, str]:
    """Return the symbols going ex-dividend within the coming days, soonest first, with the date.

    Only declared dates count. A symbol the vendor cannot answer for is left out.
    """
    from datetime import timedelta

    from equicast.errors import MarketDataError
    from equicast.watchlists._builtins._settings import _setting

    first = today.isoformat()
    last = (today + timedelta(days=int(_setting("ex_dividend_days")))).isoformat()
    found: list[tuple[str, str]] = []
    for symbol in symbols:
        try:
            day = ex_dividend(symbol)
        except MarketDataError:
            continue
        if day and first <= day <= last:
            found.append((day, symbol))
    return {symbol: day for day, symbol in sorted(found)}
