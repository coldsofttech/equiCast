"""Fetching each dataset of one symbol and storing it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market._info import _InfoStore
    from equicast.market._provider import MarketDataProvider
    from equicast.market._store import _MarketStore

# Fetched after the batched prices and FX pairs. The recent daily bars come first, as they are what
# a value chart needs. A stage is fetched for every
# symbol before the next one starts; the datasets of a stage go symbol by symbol, so the
# instrument and the profile of a symbol, which read the same vendor data, are fetched one right
# after the other.
# The two lanes run at the same time, each with its own stages in order: history requests have
# their own limiter at the vendor, so they do not wait behind instrument details and the like.
_HISTORY_LANE = (("bars_recent",), ("intraday_5m",), ("intraday_1h",), ("bars_full",))
_INFO_LANE = (
    ("instrument", "profile"),
    ("market_state",),
    ("fund_facts",),
    ("fund_holdings",),
    ("icon",),
    ("fundamentals",),
    ("events",),
    ("news",),
    ("dividends",),
)
_LANES = (_HISTORY_LANE, _INFO_LANE)
_FUND_TYPES = ("ETF", "MUTUALFUND")
_STAGES = tuple(stage for lane in _LANES for stage in lane)
_DATASETS = tuple(dataset for stage in _STAGES for dataset in stage)


def _info_of(store: _MarketStore) -> _InfoStore:
    """Return the tables of instrument details, profiles and icons in the store's database."""
    from equicast.market._info import _InfoStore
    from equicast.market._settings import CacheTtls

    return _InfoStore(store._database, CacheTtls())


def _fetch_icon(provider: MarketDataProvider, symbol: str, store: _MarketStore) -> Any:
    """Return what to store for a symbol's icon: ``(domain, image, details)``, or ``None``.

    ``None`` means there is nothing to do: the symbol has no website, or its domain's icon is
    already fresh (another symbol on the same domain fetched it). The details come along only if
    the website was not yet known and had to be asked for.
    """
    from equicast.market._icons import domain_of

    info = _info_of(store)
    website, details = info._website(symbol), None
    if not website:
        details = provider.details(symbol)
        website = details.website if details is not None else ""
    domain = domain_of(website)
    if domain is None:
        return None if details is None else (None, None, details)
    kept = info._icons._get(domain)
    if kept is not None and kept[1]:
        return None if details is None else (None, None, details)
    return domain, provider.icon(website), details


def _fetch_fund_facts(provider: MarketDataProvider, symbol: str, store: _MarketStore) -> Any:
    """Return a fund's facts; anything that is not an ETF or fund gets none, without a request."""
    from equicast.market._models import FundFacts

    kind = store._instruments([symbol]).get(symbol, ("", ""))[0]
    return provider.fund_facts(symbol) if kind.upper() in _FUND_TYPES else FundFacts()


def _fetch_fund_holdings(provider: MarketDataProvider, symbol: str, store: _MarketStore) -> Any:
    """Return a fund's holdings; anything that is not an ETF or fund gets none, with no request."""
    kind = store._instruments([symbol]).get(symbol, ("", ""))[0]
    return provider.fund_holdings(symbol) if kind.upper() in _FUND_TYPES else None


def _fetch(provider: MarketDataProvider, symbol: str, dataset: str, store: _MarketStore) -> Any:
    """Ask the vendor for one dataset of a symbol."""
    from equicast.market._sync._settings import _settings

    if dataset == "icon":
        return _fetch_icon(provider, symbol, store)
    if dataset == "market_state":
        from equicast.market._sync._exchange_state import _fetch_market_state

        return _fetch_market_state(provider, symbol, store)
    if dataset == "fund_facts":
        return _fetch_fund_facts(provider, symbol, store)
    if dataset == "fund_holdings":
        return _fetch_fund_holdings(provider, symbol, store)
    if dataset == "bars_recent":
        return provider.recent_history(symbol, _settings()["bars_recent_years"])
    if dataset.startswith("intraday_"):
        return provider.intraday(symbol, dataset.removeprefix("intraday_"))
    return {
        "bars_full": provider.history,
        "instrument": provider.details,
        "profile": provider.profile,
        "fundamentals": provider.fundamentals,
        "events": provider.events,
        "dividends": provider.dividends,
        "news": provider.news,
    }[dataset](symbol)


def _save(
    store: _MarketStore, symbol: str, dataset: str, result: Any
) -> tuple[str | None, str | None]:
    """Store a fetched dataset; return the ``(oldest, newest)`` time it covers, if it has any."""
    from datetime import date, timedelta

    from equicast.market._sync._settings import _settings

    settings = _settings()
    if dataset.startswith("intraday_"):
        keep = settings[f"{dataset}_days"]
        if result.session_start is not None and result.session_end is not None:
            # Both bar sizes share the session, so it is kept once for the symbol.
            store._save_document(
                symbol,
                "intraday_session",
                {"start": result.session_start, "end": result.session_end},
            )
        return store._save_intraday(symbol, dataset.removeprefix("intraday_"), result.bars, keep)
    if dataset.startswith("bars"):
        # Only the latest days are rewritten once history is stored; the full fetch rewrites all,
        # as splits and dividends can change old bars.
        newest = store._coverage(symbol, "bars_recent")[1] if dataset == "bars_recent" else None
        since = None
        if newest:
            since = (
                date.fromisoformat(newest) - timedelta(days=settings["bars_overlap_days"])
            ).isoformat()
        store._save_bars(symbol, result, since)
        days = [bar.day.isoformat() for bar in result]
        return (min(days), max(days)) if days else (None, None)
    if dataset == "fund_holdings":
        store._save_fund_holdings(symbol, result)
    elif dataset in ("instrument", "profile", "icon"):
        _save_info(store, symbol, dataset, result)
    else:
        store._save_document(symbol, dataset, result)
    return None, None


def _save_info(store: _MarketStore, symbol: str, dataset: str, result: Any) -> None:
    """Keep a fetched instrument, profile or icon in its own table."""
    info = _info_of(store)
    if dataset == "instrument" and result is not None:
        info._instruments._put(symbol, result)
    elif dataset == "profile" and result is not None:
        info._profiles._put(symbol, result)
    elif dataset == "icon" and result is not None:
        domain, image, details = result
        if details is not None:
            info._instruments._put(symbol, details)
        if domain is not None:
            info._icons._put(domain, image)
