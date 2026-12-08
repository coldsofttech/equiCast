import pytest
from sqlalchemy.orm import Session

from equicast_screener._models import Scope, ScopeRule
from equicast_screener._store._read._scope import (
    _growth_count,
    _impact,
    _options,
    _regions,
    _scope_condition,
    _scope_symbols,
)

from ..conftest import instrument


def _scope(*rules: tuple[str, ...], limit: int | None = None) -> Scope:
    return Scope(
        rules=tuple(ScopeRule(field, tuple(values)) for field, *values in rules), limit=limit
    )


def test_everything_covers_every_security_and_is_none(market: Session) -> None:
    everything = Scope(everything=True, rules=(ScopeRule("type", ("ETF",)),))

    assert _scope_symbols(market, everything) is None


def test_a_scope_without_rules_covers_nothing(market: Session) -> None:
    assert _scope_symbols(market, Scope()) == set()


def test_values_in_a_rule_are_alternatives(market: Session) -> None:
    assert _scope_symbols(market, _scope(("region", "DE", "MX"))) == {"SAP", "AAPL.MX"}


def test_a_security_matching_any_rule_is_in_scope(market: Session) -> None:
    found = _scope_symbols(market, _scope(("type", "ETF"), ("sector", "Tech")))

    assert found == {"SPY", "AAPL", "MSFT", "SAP", "AAPL.MX", "NOPRICE"}


def test_the_limit_keeps_the_largest_by_market_cap(market: Session) -> None:
    assert _scope_symbols(market, _scope(("sector", "Tech"), limit=2)) == {"MSFT", "AAPL"}


@pytest.mark.parametrize("kind", ["INDEX", "CURRENCY", "FUTURE", "CRYPTOCURRENCY"])
def test_the_limit_never_trims_types_without_a_market_cap(session: Session, kind: str) -> None:
    session.add_all(
        [
            instrument("BIG", region="US", market_cap_usd=3e12),
            instrument("SMALL", region="US", market_cap_usd=1e9),
            instrument("OTHER1", type=kind, region="UK"),
            instrument("OTHER2", type=kind, region="DE"),
        ]
    )
    session.commit()

    found = _scope_symbols(session, _scope(("region", "US"), ("type", kind), limit=1))

    assert found == {"BIG", "OTHER1", "OTHER2"}


def test_named_tickers_are_kept_beyond_the_limit(market: Session) -> None:
    found = _scope_symbols(market, _scope(("sector", "Tech"), ("tickers", "sap"), limit=1))

    assert found == {"MSFT", "SAP"}


def test_securities_without_figures_can_be_left_out(market: Session) -> None:
    assert _scope_symbols(market, _scope(("sector", "Tech")), ready_only=True) == {
        "AAPL",
        "MSFT",
        "SAP",
        "AAPL.MX",
    }


def test_a_rule_without_values_matches_nothing(market: Session) -> None:
    assert _scope_symbols(market, _scope(("region",))) == set()


def test_the_condition_is_none_for_everything_and_false_for_no_rules(market: Session) -> None:
    assert _scope_condition(Scope(everything=True)) is None
    assert _scope_condition(Scope()) is not None


def test_the_impact_counts_what_is_in_scope_and_not_looked_up_yet(market: Session) -> None:
    market.add(instrument("DONE", sector="Tech", cagr_at=1.0))
    market.commit()

    covered = _impact(market, _scope(("sector", "Tech")))

    assert (covered.total, covered.in_scope, covered.to_download) == (8, 6, 5)


def test_the_impact_of_everything_is_the_whole_market(market: Session) -> None:
    covered = _impact(market, Scope(everything=True))

    assert (covered.total, covered.in_scope, covered.to_download) == (7, 7, 7)


def test_the_options_count_each_value_largest_first(market: Session) -> None:
    found = _options(market)

    assert found.total == 7
    assert found.fields["type"] == (("EQUITY", 6), ("ETF", 1))
    assert found.fields["region"][0] == ("US", 3)
    assert found.fields["sector"] == (("Tech", 5),)
    assert "tickers" not in found.fields
    assert found.details_ready is True


def test_the_details_are_not_ready_before_any_sector_is_known(session: Session) -> None:
    session.add(instrument("AAPL"))
    session.commit()

    assert _options(session).details_ready is False


def test_regions_lists_those_with_securities(market: Session) -> None:
    assert _regions(market) == {"US", "DE", "MX"}


def test_the_growth_count_ignores_securities_without_it(market: Session) -> None:
    assert _growth_count(market) == 3
