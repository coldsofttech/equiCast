"""Which securities get their website, growth and chart looked up."""

from dataclasses import dataclass


MAX_GROWTH_YEARS = 10


@dataclass(frozen=True)
class ScopeRule:
    """One include rule: a security matches when its ``field`` is any of the ``values``.

    The field is ``type``, ``region``, ``exchange``, ``sector`` or ``industry``, or ``tickers``
    for a list of symbols that are always included.
    """

    field: str
    values: tuple[str, ...]


@dataclass(frozen=True)
class Scope:
    """The securities the second step of a refresh looks up; the first step always covers all.

    A security is in scope if any rule matches it. ``everything`` ignores the rules. ``limit``
    keeps only that many of the securities the rules match, the largest by market cap; a ticker
    in a ``tickers`` rule is kept whatever its size. ``growth_years`` is how many years back the
    growth and the price chart of the securities in scope reach.
    """

    everything: bool = False
    rules: tuple[ScopeRule, ...] = ()
    limit: int | None = None
    growth_years: int = 1


@dataclass(frozen=True)
class ScopeImpact:
    """What a scope covers: the securities known, those in scope and those still to download."""

    total: int
    in_scope: int
    to_download: int


@dataclass(frozen=True)
class ScopeOptions:
    """The values each rule field can take, with how many securities have each."""

    total: int
    fields: dict[str, tuple[tuple[str, int], ...]]
    details_ready: bool  # whether the sectors and industries are known yet
